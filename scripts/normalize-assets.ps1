param(
    [string]$SourceRoot,
    [string]$DestinationRoot = (Join-Path $PSScriptRoot "..\assets\video")
)

$ErrorActionPreference = "Stop"

function ConvertFrom-Utf8Base64([string]$Value) {
    return [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($Value))
}

if (-not $SourceRoot) {
    $SourceRoot = ConvertFrom-Utf8Base64 "RDpcQUnnlJ/miJDmlofku7Zc5qyn5rSy6KeG6aKR"
}

New-Item -ItemType Directory -Force -Path $DestinationRoot | Out-Null

$assets = [ordered]@{
    (ConvertFrom-Utf8Base64 "5ZCR5pel6JG15qK16auYXOWQkeaXpeiRteaitemrmC0xLm1wNA==") = "van-gogh-1.mp4"
    (ConvertFrom-Utf8Base64 "5ZCR5pel6JG15qK16auYXOWQkeaXpeiRteaitemrmC0yLm1wNA==") = "van-gogh-2.mp4"
    (ConvertFrom-Utf8Base64 "5pav5ruV5Z+O5aChXOaWr+a7leWfjuWgoS0xLm1wNA==") = "steen-castle.mp4"
    (ConvertFrom-Utf8Base64 "5paw5aSp6bmF5aCh6L+c5pmvXOaWsOWkqem5heWgoei/nOaZry0xLm1wNA==") = "neuschwanstein.mp4"
    (ConvertFrom-Utf8Base64 "5pif57qn6YWS5bqX5aSn5Y6FXOaYn+e6p+mFkuW6l+Wkp+WOhS0xLm1wNA==") = "hotel-lobby.mp4"
    (ConvertFrom-Utf8Base64 "5qyn5rSy5peF5ri45aSn5be05aSW6KeCXOasp+a0suaXhea4uOWkp+W3tOWkluingi0xLm1wNA==") = "tour-bus.mp4"
    (ConvertFrom-Utf8Base64 "5rW35rup6L656Zyy5aSp5ZKW5ZWh6aaGXOa1t+a7qei+uemcsuWkqeWSluWVoemmhi0xLm1wNA==") = "beach-cafe.mp4"
    (ConvertFrom-Utf8Base64 "54yq6IKY6aSQXOeMquiCmOmkkC0xLm1wNA==") = "pork-knuckle.mp4"
    (ConvertFrom-Utf8Base64 "57q95Lym5aChXOe6veS8puWgoS0xLm1wNA==") = "nuremberg.mp4"
    (ConvertFrom-Utf8Base64 "57u05bCU6Iyo5aCh5a6rXOe7tOWwlOiMqOWgoeWuqy0xLm1wNA==") = "wurzburg.mp4"
    (ConvertFrom-Utf8Base64 "572X6IW+5aChXOe9l+iFvuWgoS0xLm1wNA==") = "rothenburg.mp4"
    (ConvertFrom-Utf8Base64 "576K6KeS5p2R5YiS6Ii5XOe+iuinkuadkeWIkuiIuS0xLm1wNA==") = "giethoorn.mp4"
    (ConvertFrom-Utf8Base64 "6aOe5py66ZmN6JC956m66ZWcXOmjnuacuumZjeiQveepuumVnC0xLm1wNA==") = "airplane.mp4"
}

foreach ($entry in $assets.GetEnumerator()) {
    $source = Join-Path $SourceRoot $entry.Key
    $destination = Join-Path $DestinationRoot $entry.Value
    if (-not (Test-Path -LiteralPath $source)) {
        throw "Missing source asset: $source"
    }

    & ffmpeg -loglevel error -y -i $source `
        -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -r 30 `
        -g 30 -keyint_min 30 -sc_threshold 0 -movflags +faststart `
        -vf "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920" `
        -c:a aac -b:a 128k -ar 48000 $destination

    if ($LASTEXITCODE -ne 0) {
        throw "FFmpeg failed for $source"
    }
}

Write-Output "Normalized $($assets.Count) clips to $DestinationRoot"
