$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$importLog = Join-Path $root 'chatcut-imports.json'
$imports = (Get-Content -LiteralPath $importLog -Encoding UTF8 -Raw | ConvertFrom-Json).imports

$prague = ($imports | Where-Object { $_.result.assetId -like 'd41bc6b8*' }).sourcePath
$viennaCafe = ($imports | Where-Object { $_.result.assetId -like '4c1e455e*' }).sourcePath
$viennaCity = ($imports | Where-Object { $_.result.assetId -like '398dc712*' }).sourcePath
$overlay = ($imports | Where-Object { $_.result.assetId -like 'e314ee90*' }).sourcePath
$output = Join-Path $root 'central_europe_13d_final_1080x1920.mp4'

$voice = 1..6 | ForEach-Object { Join-Path $root ('voice\{0:D2}.mp3' -f $_) }
$required = @($prague, $viennaCafe, $viennaCity, $overlay) + $voice
foreach ($path in $required) {
    if (-not (Test-Path -LiteralPath $path)) {
        throw "Missing media: $path"
    }
}

# The six narration clips total 44.232 seconds. Source audio is intentionally omitted.
$filter = @'
[0:v]trim=start=0:end=8.424,setpts=PTS-STARTPTS,scale=1080:1920:flags=lanczos,fps=30,format=yuv420p[v0];
[2:v]trim=start=0:end=4.992,setpts=PTS-STARTPTS,scale=1080:1920:flags=lanczos,fps=30,format=yuv420p[v1];
[1:v]trim=start=0:end=8.400,setpts=PTS-STARTPTS,scale=1080:1920:flags=lanczos,fps=30,format=yuv420p[v2];
[0:v]trim=start=8.042:end=17.066,setpts=PTS-STARTPTS,scale=1080:1920:flags=lanczos,fps=30,format=yuv420p[v3];
[2:v]trim=start=6:end=13.656,setpts=PTS-STARTPTS,scale=1080:1920:flags=lanczos,fps=30,format=yuv420p[v4];
[1:v]trim=start=16:end=21.736,setpts=PTS-STARTPTS,scale=1080:1920:flags=lanczos,fps=30,format=yuv420p[v5];
[v0][v1][v2][v3][v4][v5]concat=n=6:v=1:a=0[bg];
[3:v]scale=1080:1920:flags=lanczos,fps=30,format=rgba[fg];
[bg][fg]overlay=0:0:format=auto:shortest=1,format=yuv420p[vout];
[4:a][5:a][6:a][7:a][8:a][9:a]concat=n=6:v=0:a=1,aresample=async=1:first_pts=0[aout]
'@

& ffmpeg -y `
    -i $prague `
    -i $viennaCafe `
    -i $viennaCity `
    -loop 1 -framerate 30 -i $overlay `
    -i $voice[0] -i $voice[1] -i $voice[2] -i $voice[3] -i $voice[4] -i $voice[5] `
    -filter_complex $filter `
    -map '[vout]' -map '[aout]' `
    -t 44.232 -r 30 `
    -c:v libx264 -preset medium -crf 18 -profile:v high -pix_fmt yuv420p `
    -c:a aac -b:a 192k -ar 48000 `
    -movflags '+faststart' $output

if ($LASTEXITCODE -ne 0) {
    throw "FFmpeg failed with exit code $LASTEXITCODE"
}

Write-Output $output
