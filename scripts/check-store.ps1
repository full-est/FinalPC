param([string]$BaseUrl = 'http://127.0.0.1:5173')
$ErrorActionPreference = 'Stop'
$api = "$BaseUrl/api/v1"
if ((Invoke-RestMethod "$api/health").status -ne 'ok') { throw 'API unavailable' }
$build = (Invoke-RestMethod "$api/builds").items | Select-Object -First 1
if (!$build.items) { throw 'Expected a populated demo catalog' }
$items = @($build.items | ForEach-Object {
    @{ component_id = $_.component.id; quantity = $_.quantity }
})
$body = @{ items = $items } | ConvertTo-Json -Depth 4
$result = Invoke-RestMethod "$api/configurator/check" -Method Post -ContentType 'application/json' -Body $body
if (!$result.compatible -or !$result.complete) { throw 'Expected a complete, compatible build' }
"OK: API, catalog, configurator (build $($build.id))"
