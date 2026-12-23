# Run from the mod root. Fit the supplied photo to the CLD civilian.large texture.
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$base='source_art/claude_apla'
ffmpeg -loglevel error -nostdin -y -i "$base/dario-amodei-900x900-2.webp" -vf 'crop=668:900:116:0,scale=156:210:flags=lanczos,setsar=1' -frames:v 1 "$base/native/claude_apla_dario.png"
if ($LASTEXITCODE -ne 0) { throw 'Portrait import failed' }
function Write-ClAplaDds($bmp,$path) {
 $width=$bmp.Width
 $height=$bmp.Height
 $stage="$path.$([guid]::NewGuid()).tmp"
 $out=[IO.BinaryWriter]::new([IO.File]::Create($stage))
 try {
  foreach($v in @(0x20534444,124,0x100f,$height,$width,($width*4),0,0,0,0,0,0,0,0,0,0,0,0,0,32,65,0,32,0xff0000,0xff00,255,-16777216,0x1000,0,0,0,0)){ $out.Write([int]$v) }
  for($j=0;$j -lt $height;$j++){for($i=0;$i -lt $width;$i++){$out.Write($bmp.GetPixel($i,$j).ToArgb())}}
 } finally {$out.Dispose();$bmp.Dispose()}
 if ((Get-Item -LiteralPath $stage).Length -ne 128+4*$width*$height) { throw "Bad DDS length: $stage" }
 [IO.File]::Move($stage,$path,$true)
}
$bmp=[Drawing.Bitmap]::FromFile((Resolve-Path "$base/native/claude_apla_dario.png"))
Write-ClAplaDds $bmp 'gfx/leaders/CLD/claude_apla_dario.dds'
