#!/usr/bin/env node
import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { createReadStream } from "node:fs";
import { stat } from "node:fs/promises";
import { basename, extname } from "node:path";

const MIN_MULTIPART_BYTES = 64 * 1024 * 1024;
const SIGN_BATCH = 32;
const RETRY_MAX = 5;
const ATTEMPT_TIMEOUT_MS = 120000;

const CONTENT_TYPES = {
  ".mp4": "video/mp4",
  ".m4v": "video/mp4",
  ".mov": "video/quicktime",
  ".webm": "video/webm",
  ".mkv": "video/x-matroska",
  ".avi": "video/x-msvideo",
  ".mp3": "audio/mpeg",
  ".m4a": "audio/mp4",
  ".aac": "audio/aac",
  ".wav": "audio/wav",
  ".ogg": "audio/ogg",
  ".opus": "audio/opus",
  ".flac": "audio/flac",
  ".weba": "audio/webm",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".png": "image/png",
  ".webp": "image/webp",
  ".avif": "image/avif",
  ".heic": "image/heic",
  ".bmp": "image/bmp",
  ".tif": "image/tiff",
  ".tiff": "image/tiff",
  ".gif": "image/gif",
};

const ASSET_TYPE_BY_EXT = {
  ".mp4": "video", ".m4v": "video", ".mov": "video", ".webm": "video",
  ".mkv": "video", ".avi": "video",
  ".mp3": "audio", ".m4a": "audio", ".aac": "audio", ".wav": "audio",
  ".ogg": "audio", ".opus": "audio", ".flac": "audio", ".weba": "audio",
  ".jpg": "image", ".jpeg": "image", ".png": "image", ".webp": "image",
  ".avif": "image", ".heic": "image", ".bmp": "image", ".tif": "image",
  ".tiff": "image",
  ".gif": "gif",
};

function die(message) {
  // Throw (not exit) so a per-file failure mid-batch can be caught and the
  // already-succeeded assets still emitted. Callers surface the message.
  throw new Error(message);
}

function log(message) {
  process.stderr.write("[chatcut-direct-upload] " + message + "\n");
}

function sleep(ms) {
  return new Promise(function (resolve) { setTimeout(resolve, ms); });
}

function retryDelayMs(attempt) {
  return Math.min(16000, 1000 * Math.pow(2, attempt - 1));
}

function isRetryable(status) {
  return status === 408 || status === 425 || status === 429 ||
    status === 500 || status === 502 || status === 503 || status === 504;
}

function extOf(name) { return extname(name).toLowerCase(); }

function contentTypeFor(name) {
  return CONTENT_TYPES[extOf(name)] || "application/octet-stream";
}

function assetTypeFor(name) {
  const type = ASSET_TYPE_BY_EXT[extOf(name)];
  if (!type) die("unsupported file extension for " + name + " (supported: video, audio, image, gif)");
  return type;
}

function parseFps(rate) {
  if (!rate) return undefined;
  const parts = String(rate).split("/");
  const numerator = Number(parts[0]);
  const denominator = parts.length > 1 ? Number(parts[1]) : 1;
  if (!denominator) return numerator > 0 ? numerator : undefined;
  const value = numerator / denominator;
  return isFinite(value) && value > 0 ? value : undefined;
}

// Best-effort ffprobe so registered assets carry the width/height/fps/duration
// the editor needs; absent it, a video/gif/image registers with no dimensions.
// Missing ffprobe is not fatal here: the backend surfaces a clear error if the
// metadata it requires is absent.
function probeMedia(path, assetType) {
  if (assetType !== "video" && assetType !== "gif" &&
      assetType !== "image" && assetType !== "audio") {
    return {};
  }
  const bin = process.env.FFPROBE_PATH || "ffprobe";
  const probe = spawnSync(
    bin,
    ["-v", "error", "-print_format", "json", "-show_format", "-show_streams", path],
    { encoding: "utf8", maxBuffer: 64 * 1024 * 1024 },
  );
  if (probe.status !== 0 || !probe.stdout) {
    log("ffprobe unavailable for " + basename(path) + "; registering without probed metadata");
    return {};
  }
  let data;
  try { data = JSON.parse(probe.stdout); } catch (error) { return {}; }
  const streams = Array.isArray(data.streams) ? data.streams : [];
  const format = data.format || {};
  const video = streams.find(function (s) { return s.codec_type === "video"; });
  const audio = streams.find(function (s) { return s.codec_type === "audio"; });
  const meta = {};
  const duration = parseFloat(format.duration || (video && video.duration) || (audio && audio.duration));
  if (isFinite(duration) && duration > 0) meta.durationInSeconds = duration;
  if (video) {
    if (video.width > 0) meta.width = video.width;
    if (video.height > 0) meta.height = video.height;
    const fps = parseFps(video.r_frame_rate || video.avg_frame_rate);
    if (fps) meta.fps = fps;
  }
  if (assetType === "video") meta.hasAudioTrack = Boolean(audio);
  return meta;
}

function applyMetadata(target, assetType, meta) {
  if (assetType === "video") {
    if (meta.durationInSeconds !== undefined) target.durationInSeconds = meta.durationInSeconds;
    if (meta.width !== undefined) target.width = meta.width;
    if (meta.height !== undefined) target.height = meta.height;
    if (meta.fps !== undefined) target.fps = meta.fps;
    if (meta.hasAudioTrack !== undefined) target.hasAudioTrack = meta.hasAudioTrack;
  } else if (assetType === "gif") {
    if (meta.durationInSeconds !== undefined) target.durationInSeconds = meta.durationInSeconds;
    if (meta.width !== undefined) target.width = meta.width;
    if (meta.height !== undefined) target.height = meta.height;
  } else if (assetType === "image") {
    if (meta.width !== undefined) target.width = meta.width;
    if (meta.height !== undefined) target.height = meta.height;
  } else if (assetType === "audio") {
    if (meta.durationInSeconds !== undefined) target.durationInSeconds = meta.durationInSeconds;
  }
  return target;
}

function parseArgs(argv) {
  const options = { token: "", endpoint: "", files: [] };
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === "--token" || arg === "--session-token") { options.token = argv[++i] || ""; }
    else if (arg === "--endpoint") { options.endpoint = argv[++i] || ""; }
    else if (arg === "--input") { options.files.push(argv[++i] || ""); }
    else if (arg.indexOf("--") === 0) { die("unknown flag " + arg); }
    else { options.files.push(arg); }
  }
  if (!options.token) die("--token is required");
  if (!options.endpoint) die("--endpoint is required");
  if (options.files.length === 0) die("at least one file path is required");
  return options;
}

async function fetchWithTimeout(url, init) {
  const controller = new AbortController();
  const timeout = setTimeout(function () { controller.abort(); }, ATTEMPT_TIMEOUT_MS);
  try {
    return await fetch(url, Object.assign({}, init, { signal: controller.signal }));
  } finally {
    clearTimeout(timeout);
  }
}

async function postJson(endpoint, token, body) {
  // Wrap in the resilient requestId envelope so a retry after a committed-but-
  // lost response replays the cached result instead of re-inserting a row.
  const payload = {
    request: body,
    requestId: "direct-" + createHash("sha256").update(JSON.stringify(body)).digest("hex"),
  };
  for (let attempt = 1; attempt <= RETRY_MAX; attempt += 1) {
    let response;
    try {
      response = await fetchWithTimeout(endpoint, {
        method: "POST",
        headers: { "Authorization": "Bearer " + token, "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
    } catch (error) {
      if (attempt < RETRY_MAX) { await sleep(retryDelayMs(attempt)); continue; }
      throw error;
    }
    const text = await response.text();
    if (response.ok) { return text ? JSON.parse(text) : {}; }
    if (attempt < RETRY_MAX && isRetryable(response.status)) {
      log("endpoint HTTP " + response.status + " (retrying): " + text.slice(0, 300));
      await sleep(retryDelayMs(attempt));
      continue;
    }
    die("token endpoint returned HTTP " + response.status + ": " + text.slice(0, 1000));
  }
}

async function putBytes(url, path, contentType, range) {
  const contentLength = range ? (range.end - range.start + 1) : (await stat(path)).size;
  for (let attempt = 1; attempt <= RETRY_MAX; attempt += 1) {
    let response;
    try {
      const headers = { "Content-Length": String(contentLength) };
      if (contentType) headers["Content-Type"] = contentType;
      response = await fetchWithTimeout(url, {
        method: "PUT",
        body: createReadStream(path, range ? { start: range.start, end: range.end } : undefined),
        duplex: "half",
        headers: headers,
      });
    } catch (error) {
      if (attempt < RETRY_MAX) { await sleep(retryDelayMs(attempt)); continue; }
      throw error;
    }
    if (response.ok) {
      const etag = response.headers.get("etag");
      return etag ? etag.replace(/^"|"$/g, "") : "";
    }
    const text = await response.text();
    if (attempt < RETRY_MAX && isRetryable(response.status)) {
      log("S3 PUT HTTP " + response.status + " (retrying)");
      await sleep(retryDelayMs(attempt));
      continue;
    }
    die("direct S3 upload failed HTTP " + response.status + ": " + text.slice(0, 500));
  }
}

async function uploadMultipart(endpoint, token, path, slot) {
  const partSize = slot.multipartPartSizeBytes;
  const partCount = slot.multipartPartCount;
  const total = (await stat(path)).size;
  const parts = [];
  for (let first = 1; first <= partCount; first += SIGN_BATCH) {
    const last = Math.min(partCount, first + SIGN_BATCH - 1);
    const signed = await postJson(endpoint, token, {
      signPartsRequest: {
        action: "sign_parts",
        fileKey: slot.fileKey,
        firstPartNumber: first,
        lastPartNumber: last,
        uploadId: slot.multipartUploadId,
      },
    });
    for (let partNumber = first; partNumber <= last; partNumber += 1) {
      const start = (partNumber - 1) * partSize;
      const end = Math.min(total - 1, start + partSize - 1);
      const etag = await putBytes(signed.partUrls[String(partNumber)], path, null, { start: start, end: end });
      if (!etag) die("multipart part " + partNumber + " returned no ETag");
      parts.push({ ETag: etag, PartNumber: partNumber });
      log("uploaded part " + partNumber + "/" + partCount);
    }
  }
  return { uploadId: slot.multipartUploadId, parts: parts };
}

async function uploadFile(endpoint, token, path) {
  const info = await stat(path);
  if (!info.size || info.size <= 0) die("file is empty: " + path);
  const filename = basename(path);
  const contentType = contentTypeFor(filename);
  const assetType = assetTypeFor(filename);
  const size = info.size;
  const useMultipart = size > MIN_MULTIPART_BYTES;
  const meta = probeMedia(path, assetType);
  log("registering " + filename + " (" + Math.round(size / (1024 * 1024)) + " MiB, " + assetType + ")");

  // prepare (not register_asset): it hands back an upload slot WITHOUT inserting
  // a pending asset row, so complete can insert + run the server-side proxy
  // transcode. register_asset+complete would double-insert the assetId.
  const prepareBody = {
    action: "prepare",
    assetType: assetType,
    contentType: contentType,
    filename: filename,
  };
  if (useMultipart) prepareBody.size = size;
  const prepared = await postJson(endpoint, token, { prepareRequest: prepareBody });
  const slot = prepared.assetUpload;
  if (!slot || !slot.assetId) die("prepare did not return an upload slot for " + filename);

  let multipart;
  if (slot.multipartUploadId && slot.multipartPartCount > 1) {
    multipart = await uploadMultipart(endpoint, token, path, slot);
  } else {
    log("uploading " + filename + " direct to storage");
    await putBytes(slot.presignedUrl, path, contentType);
  }

  // complete inserts the asset and, for video, triggers the backend proxy
  // transcode so the player gets a browser-aligned proxy, not the raw file.
  const completeBody = applyMetadata({
    action: "complete",
    assetId: slot.assetId,
    fileKey: slot.fileKey,
    filename: filename,
    readUrl: slot.readUrl,
    size: size,
    type: assetType,
    startTranscription: true,
  }, assetType, meta);
  if (multipart) completeBody.multipart = multipart;
  const done = await postJson(endpoint, token, { completeRequest: completeBody });
  log("registered asset " + slot.assetId);
  return {
    assetId: slot.assetId,
    filename: filename,
    assetType: assetType,
    readUrl: slot.readUrl,
    transcription: done && done.transcription ? done.transcription : undefined,
  };
}

async function main() {
  const options = parseArgs(process.argv.slice(2));
  const assets = [];
  for (const file of options.files) {
    try {
      assets.push(await uploadFile(options.endpoint, options.token, file));
    } catch (error) {
      const message = error && error.message ? error.message : String(error);
      log("upload failed for " + basename(file) + ": " + message);
      process.stdout.write(JSON.stringify({ ok: false, count: assets.length, assets: assets, failedFile: basename(file), error: message }, null, 2) + "\n");
      process.exit(1);
    }
  }
  process.stdout.write(JSON.stringify({ ok: true, count: assets.length, assets: assets }, null, 2) + "\n");
}

main().catch(function (error) {
  process.stderr.write("[chatcut-direct-upload] " + (error && error.message ? error.message : String(error)) + "\n");
  process.exit(1);
});
