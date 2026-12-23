# Run from the mod root. Import the supplied front view into uncompressed BGRA game textures.
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$dir='source_art/claude_apla/switchboard'
# Decode the original losslessly for the System.Drawing texture importer.
ffmpeg -nostdin -loglevel error -y -i "$dir/claude.webp" -frames:v 1 "$dir/claude_decoded.png"
if ($LASTEXITCODE -ne 0) { throw 'WebP decode failed' }
$img=[Drawing.Bitmap]::FromFile((Resolve-Path "$dir/claude_decoded.png"))
function Export-ClAplaTexture($name,$x,$y,$w,$h,$width,$height,$key) {
 $bmp=[Drawing.Bitmap]::new($width,$height)
 $g=[Drawing.Graphics]::FromImage($bmp)
 $g.InterpolationMode='HighQualityBicubic'
 $g.DrawImage($img,[Drawing.Rectangle]::new(0,0,$width,$height),$x,$y,$w,$h,[Drawing.GraphicsUnit]::Pixel)
 $g.Dispose()
 if($key) {
  # Only key the border-connected paper. Preserve white details inside the outline.
  $q=[Collections.Generic.Queue[int]]::new()
  for($i=0;$i -lt $height;$i++){ $q.Enqueue($i*$width);$q.Enqueue(($i+1)*$width-1) }
  while($q.Count){
   $i=$q.Dequeue()
   $a=$i%$width
   $b=[math]::Floor($i/$width)
   $c=$bmp.GetPixel($a,$b)
   if(!$c.A -or $c.R -lt 238 -or $c.G -lt 238 -or $c.B -lt 238){continue}
   $bmp.SetPixel($a,$b,[Drawing.Color]::Transparent)
   if($a -gt 0){$q.Enqueue($i-1)}
   if($a+1 -lt $width){$q.Enqueue($i+1)}
   if($b -gt 0){$q.Enqueue($i-$width)}
   if($b+1 -lt $height){$q.Enqueue($i+$width)}
  }
 }
 $bmp.Save("$dir/$name.png",[Drawing.Imaging.ImageFormat]::Png)
 Write-ClAplaDds $bmp "gfx/interface/claude_apla/claude_apla_switchboard_$name.dds"
}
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
try {
 Export-ClAplaTexture leader 180 4 234 315 156 210 $true
 Export-ClAplaTexture face 8 4 572 1001 88 154 $true
 # TFR uses a 500x250 report frame. Use the original dispatch screen and the supplied face at native aspect.
 $board=[Drawing.Bitmap]::new(500,250)
 $view=[Drawing.Graphics]::FromImage($board)
 $view.InterpolationMode='HighQualityBicubic'
 $screen=[Drawing.Bitmap]::FromFile((Resolve-Path 'source_art/claude_apla/native/06_event_rescue_dispatch_room_210x176.png'))
 $view.DrawImage($screen,0,0,298,250)
 $view.DrawImage($img,[Drawing.Rectangle]::new(298,0,202,250),174,3,242,300,[Drawing.GraphicsUnit]::Pixel)
 $view.Dispose()
 $screen.Dispose()
 $board.Save("$dir/call.png",[Drawing.Imaging.ImageFormat]::Png)
 Write-ClAplaDds $board 'gfx/interface/claude_apla/claude_apla_switchboard_call.dds'
 # Master images remain at their source size. Fit the complete composition in a TFR monitor frame.
 foreach($stem in 'rescue_dispatch_room','unmanned_inauguration'){
  $source=Get-ChildItem 'source_art/claude_apla/native' -Filter "*event_${stem}_210x176.png"
  $master=[Drawing.Bitmap]::FromFile($source.FullName)
  $board=[Drawing.Bitmap]::new(500,250)
  $view=[Drawing.Graphics]::FromImage($board)
  $view.Clear([Drawing.Color]::FromArgb(9,13,14))
  $view.InterpolationMode='HighQualityBicubic'
  $view.DrawImage($master,101,0,298,250)
  $pen=[Drawing.Pen]::new([Drawing.Color]::FromArgb(172,126,68),2)
  $font=[Drawing.Font]::new('Consolas',10,[Drawing.FontStyle]::Bold)
  $brush=[Drawing.SolidBrush]::new([Drawing.Color]::FromArgb(224,181,111))
  foreach($x in 12,411) {
   $view.DrawLine($pen,$x,14,($x+76),14)
   $view.DrawLine($pen,$x,235,($x+76),235)
   for($row=0;$row -lt 13;$row++) {
    $y=64+10*$row
    $view.DrawLine($pen,$x,$y,($x+8),$y)
    $view.DrawLine($pen,($x+68),$y,($x+76),$y)
   }
  }
  $view.DrawString('C L A U D E',$font,$brush,11,24)
  $view.DrawString('CH  /  01',$font,$brush,412,24)
  $view.DrawString('INTERNAL',$font,$brush,16,208)
  $view.DrawString('SECURE',$font,$brush,420,208)
  $view.DrawString('REC',$font,$brush,31,117)
  $view.DrawString('LIVE',$font,$brush,433,117)
  $pen.Dispose();$brush.Dispose();$font.Dispose();$view.Dispose();$master.Dispose()
  $board.Save("$dir/$stem.png",[Drawing.Imaging.ImageFormat]::Png)
  Write-ClAplaDds $board "gfx/event_pictures/claude_apla/event_claude_apla_$stem.dds"
 }
 Export-ClAplaTexture circle 175 1 240 240 124 124 $true
} finally {$img.Dispose()}
