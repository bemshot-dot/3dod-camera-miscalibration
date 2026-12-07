# Bảng theo dõi máy Vast (chỉ đọc log, không ảnh hưởng tiến trình). Thoát: Ctrl+C
$ErrorActionPreference = 'SilentlyContinue'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$Host.UI.RawUI.WindowTitle = 'StreamPETR · nuScenes val · Vast monitor'
try { $Host.UI.RawUI.BackgroundColor = 'Black' } catch {}
$HOST_ = 'root@92.49.17.100'; $PORT = 23913; $GIA = 0.562; $HAN = [int]((Get-Date '2026-11-28 17:05') - (Get-Date '2026-11-28 08:51:33')).TotalSeconds
$TEN = @{ goc='Không lệch'; dot_ngot_5='Cả 6 cam lệch 5° (khung 20)'; mot_cam_5='1 cam lệch 5° (khung 20)'; co_san_5='Lệch 5° từ đầu';
          dot_ngot_2='Cả 6 cam lệch 2°'; mot_cam_2='1 cam lệch 2°'; tam_thoi_5='Lệch tạm thời 5°'; co_san_2='Lệch 2° từ đầu'; dot_ngot_1='Cả 6 cam lệch 1°' }

function Thanh($p, $w = 30) { $p = [math]::Max([double]0, [math]::Min([double]1, [double]$p)); $n = [int]($p * $w); ('█' * $n) + ('░' * ($w - $n)) }
function Dong($nhan, $giatri, $mau = 'Gray') { Write-Host ('  {0,-14}' -f $nhan) -NoNewline -ForegroundColor DarkGray; Write-Host $giatri -ForegroundColor $mau }
function TG($s) { '{0}h{1:00}m' -f [int][math]::Floor($s / 3600), [int][math]::Floor(($s % 3600) / 60) }

while ($true) {
  $raw = ssh -o BatchMode=yes -o ConnectTimeout=15 -p $PORT $HOST_ 'bash /workspace/trang_thai.sh' 2>$null
  Clear-Host
  $w = 78
  Write-Host ('╔' + ('═' * $w) + '╗') -ForegroundColor Cyan
  Write-Host ('║' + ('  STREAMPETR · nuScenes val (150 cảnh) · Vast 2× RTX 3090'.PadRight($w)) + '║') -ForegroundColor Cyan
  Write-Host ('╚' + ('═' * $w) + '╝') -ForegroundColor Cyan
  if (-not $raw) { Write-Host "`n  Không kết nối được máy (có thể máy đã tự tắt). Thử lại sau 15 giây..." -ForegroundColor Red; Start-Sleep 15; continue }
  $gpu = @(); $kb = @(); $tc = @(); $ft = @(); $buoc2 = $null; $xong2 = $false
  foreach ($l in $raw) {
    $f = $l -split '\|'
    switch ($f[0]) {
      'THOI_GIAN' { $tg = [int]$f[1] }
      'BUOC'      { $buoc = $f[1] }
      'TAI'       { $tai = $f }
      'CAI'       { $cai = $f[1] }
      'INFO'      { $info = $f[1] }
      'GPU'       { $gpu += ,$f }
      'CPU'       { $cpu = [double]$f[1] }
      'KB'        { $kb += ,$f }
      'XONG'      { $xong = $true }
      'TAT'       { $tat = $f[1] }
      'BUOC2'     { $buoc2 = $f[1] }
      'TC'        { $tc += ,$f }
      'FT'        { $ft += ,$f }
      'XONG2'     { $xong2 = $true }
    }
  }
  Write-Host ''
  Dong 'Đã chạy' ('{0}    chi phí ~ ${1:N2}    tự tắt sau {2}' -f (TG $tg), ($tg * $GIA / 3600), (TG ($HAN - $tg))) 'White'
  Dong 'Bước hiện tại' $buoc 'Yellow'
  Write-Host ''
  Write-Host '  DỮ LIỆU & MÔI TRƯỜNG' -ForegroundColor Cyan
  $p = [int]$tai[1] / [int]$tai[2]
  Dong 'Tải nuScenes' ('{0} {1}/{2} gói · {3}' -f (Thanh $p), $tai[1], $tai[2], $tai[3]) ($(if ($p -ge 1) {'Green'} else {'White'}))
  Dong 'Cài đặt' $cai ($(if ($cai -like 'xong (mã 0)') {'Green'} elseif ($cai -like 'xong*') {'Red'} else {'White'}))
  if ($info) { Dong 'File info val' $info 'White' }
  Write-Host ''
  Write-Host '  PHẦN CỨNG' -ForegroundColor Cyan
  foreach ($g in $gpu) { Dong ("GPU $($g[1])") ('{0} {1,3}%   VRAM {2,5} MB   {3}°C' -f (Thanh ([int]$g[2] / 100)), $g[2], $g[3], $g[4]) 'White' }
  Dong 'CPU' ('{0} {1,3:N0}%' -f (Thanh ($cpu / 100)), $cpu) 'White'
  Write-Host ''
  Write-Host '  9 KỊCH BẢN LỆCH CALIBRATION' -ForegroundColor Cyan
  Write-Host ('  {0,-12} {1,-30} {2}' -f 'Kịch bản', 'Mô tả', 'Trạng thái') -ForegroundColor DarkGray
  Write-Host ('  ' + ('─' * 76)) -ForegroundColor DarkGray
  foreach ($k in $kb) {
    $t = $k[1]; $moTa = $TEN[$t]
    if ($k[2] -eq 'xong') { $tt = '✔ ' + $k[3]; $m = 'Green' }
    elseif ($k[2] -eq 'chay') {
      if ($k[3] -match '(\d+)/(\d+).*ETA:\s*(\d+)s') { $tt = '{0} {1}/{2} · còn {3} phút' -f (Thanh ([int]$Matches[1] / [int]$Matches[2]) 16), $Matches[1], $Matches[2], [int]([int]$Matches[3] / 60) }
      else { $tt = '▶ ' + $k[3] }
      $m = 'Yellow'
    } else { $tt = '· đang chờ'; $m = 'DarkGray' }
    Write-Host ('  {0,-12} {1,-30} ' -f $t, $moTa) -NoNewline; Write-Host $tt -ForegroundColor $m
  }
  Write-Host ''
  Write-Host '  TUẦN 2 · TINH CHỈNH 2 EPOCH (a: không nhiễu · b: nhiễu yaw ±5°)' -ForegroundColor Cyan
  if ($buoc2) { Dong 'Bước' $buoc2 'Yellow' }
  foreach ($c in $tc) {
    if ($buoc2 -match 'đánh giá|kết thúc|XONG') { Dong ("Bản ($($c[1]))") ((Thanh 1 24) + ' huấn luyện xong 28130/28130') 'Green' }
    elseif ($c[2] -match 'Iter \[(\d+)/(\d+)\].*eta: ([^,]+)') { $da = [double]$Matches[1]; $tong = [double]$Matches[2]; $con = $Matches[3]; $bar = Thanh ($da / $tong) 24; Dong ("Bản ($($c[1]))") ('{0} {1}/{2} bước · còn {3}' -f $bar, $da, $tong, $con) 'Yellow' }
  }
  foreach ($r in $ft) { Dong ("Đánh giá ($($r[1]))") ('{0,-10} mAP {1}' -f $r[2], ($r[3] -replace ' ', '  NDS ')) 'Green' }
  if ($xong2) { Write-Host '  ✔ TUẦN 2 XONG — máy tự tắt sau 20 phút.' -ForegroundColor Green }
  Write-Host ''
  if ($xong) { Write-Host '  ✔ TUẦN 1 XONG — kết quả đã về laptop.' -ForegroundColor Green }
  if ($tat)  { if ($tat -like '*bỏ qua*') { Write-Host '  Lệnh tự tắt sau tuần 1 đã được hoãn (tuần 2 đang chạy tiếp) - máy vẫn chạy bình thường.' -ForegroundColor DarkGray } else { Write-Host "  Tắt máy: $tat" -ForegroundColor Magenta } }
  Write-Host ('  Cập nhật {0} · làm mới mỗi 15 giây · Ctrl+C để thoát (chỉ xem, không ảnh hưởng máy)' -f (Get-Date -Format 'HH:mm:ss')) -ForegroundColor DarkGray
  Start-Sleep 15
}
