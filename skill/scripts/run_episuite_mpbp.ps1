# EPI Suite (MPBPWIN v1.43) 를 SMILES 목록에 대해 돌려 끓는점/녹는점/증기압을 받아온다.
#
# 왜 이렇게 하는가:
#   EPI Suite 는 명령행 출력을 지원하지 않는 Win32 GUI 프로그램이다. 그래서 창을 띄우고
#   SMILES 입력란에 값을 넣은 뒤 Calculate 를 눌러, 결과 창의 [Copy] 메뉴로 본문을 받아온다.
#   창은 화면 밖으로 옮겨 사용자 화면을 가리지 않게 한다.
#
# 주의: [Copy] 는 윈도 클립보드를 사용한다. 실행 중에는 클립보드 내용이 바뀐다.
#
# 사용:
#   powershell -File run_episuite_mpbp.ps1 -EpiDir <EPI Suite 폴더> -Out <결과 json>

param(
  [Parameter(Mandatory = $true)][string]$EpiDir,
  [Parameter(Mandatory = $true)][string]$Out,
  # 창 제어가 가끔 실패한다. 실패한 물질만 다시 돌리려면 key 를 적는다.
  # 결과는 -Out 파일에 합쳐진다 (같은 key 는 새 값으로 바뀐다).
  [string[]]$Only = @()
)

$ErrorActionPreference = "Stop"

# 분석 대상: 조건 예측 모델이 제시한 용매들
$TARGETS = @(
  @{ key = "dmf";       smiles = "CN(C)C=O";  name = "N,N-다이메틸폼아마이드 (DMF)"; used = "1단계 Parrot 1위 용매" },
  @{ key = "dmso";      smiles = "CS(C)=O";   name = "다이메틸설폭사이드 (DMSO)";     used = "1단계 ASKCOS 4위 용매" },
  @{ key = "methanol";  smiles = "CO";        name = "메탄올";                      used = "1단계 Parrot 2위 용매" },
  @{ key = "water";     smiles = "O";         name = "물";                          used = "2단계 Parrot 1위 용매" },
  @{ key = "toluene";   smiles = "Cc1ccccc1"; name = "톨루엔";                      used = "2단계 ASKCOS 1위 용매" },
  @{ key = "dioxane";   smiles = "C1COCCO1";  name = "1,4-다이옥산";                 used = "2단계 ASKCOS 3위 용매" },
  @{ key = "pyridine";  smiles = "c1ccncc1";  name = "피리딘";                      used = "2단계 Parrot 2위 용매" },

  # 반응에 등장하는 물질들. 용매만 보면 "그 온도로 올릴 수 있는가" 까지만 알 수 있고,
  # 그 온도에서 반응물·중간체·생성물이 녹아 있는지 굳어 있는지는 알 수 없다.
  # 녹는점이 반응 온도보다 높으면 고체로 남아 반응이 어려워지고, 끓는점이 낮으면 날아간다.
  @{ key = "bromothiophenol"; smiles = "Sc1ccccc1Br";                       name = "2-브로모싸이올페놀";    used = "1단계 반응물" },
  @{ key = "iododimethylbenzene"; smiles = "Cc1ccc(I)c(C)c1";               name = "1-요오도-2,4-다이메틸벤젠"; used = "1단계 반응물" },
  @{ key = "intermediate";    smiles = "Cc1ccc(Sc2ccccc2Br)c(C)c1";         name = "1단계 중간체 (싸이오에터)"; used = "1단계 생성물 / 2단계 반응물" },
  @{ key = "piperazine";      smiles = "C1CNCCN1";                          name = "피페라진";              used = "2단계 반응물" },
  @{ key = "vortioxetine";    smiles = "Cc1ccc(Sc2ccccc2N2CCNCC2)c(C)c1";   name = "보티옥세틴";            used = "2단계 생성물 (목표 물질)" }
)

if ($Only.Count -gt 0) {
  # powershell -File 로 넘기면 "a,b,c" 가 배열이 아니라 한 덩어리 문자열로 들어온다.
  # 쉼표와 공백으로 직접 쪼갠다.
  $Only = @($Only | ForEach-Object { $_ -split '[,\s]+' } | Where-Object { $_ })
  $TARGETS = @($TARGETS | Where-Object { $Only -contains $_.key })
  if ($TARGETS.Count -eq 0) { throw "-Only 에 적은 key 가 대상 목록에 없다." }
  Write-Output "지정한 $($TARGETS.Count) 종만 돌린다: $($TARGETS.key -join ', ')"
}

$sig = @'
using System;using System.Text;using System.Collections.Generic;using System.Runtime.InteropServices;
public class Epi {
  public delegate bool EnumProc(IntPtr h, IntPtr p);
  [DllImport("user32.dll")] public static extern bool EnumChildWindows(IntPtr h, EnumProc cb, IntPtr p);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc cb, IntPtr p);
  [DllImport("user32.dll")] public static extern int GetWindowThreadProcessId(IntPtr h, out int pid);
  [DllImport("user32.dll", CharSet=CharSet.Ansi)] public static extern int GetClassName(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll", CharSet=CharSet.Ansi)] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern int GetDlgCtrlID(IntPtr h);
  [DllImport("user32.dll")] public static extern IntPtr GetMenu(IntPtr h);
  [DllImport("user32.dll")] public static extern int GetMenuItemCount(IntPtr m);
  [DllImport("user32.dll", CharSet=CharSet.Ansi)] public static extern int GetMenuStringA(IntPtr m,int id,StringBuilder s,int n,int f);
  [DllImport("user32.dll")] public static extern int GetMenuItemID(IntPtr m,int pos);
  [DllImport("user32.dll", EntryPoint="SendMessageA", CharSet=CharSet.Ansi)] public static extern IntPtr SendMsgStr(IntPtr h,int m,IntPtr w,string l);
  [DllImport("user32.dll", EntryPoint="SendMessageA")] public static extern IntPtr SendMsg(IntPtr h,int m,IntPtr w,IntPtr l);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int c);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h,IntPtr a,int x,int y,int cx,int cy,uint f);
  public static List<IntPtr> Kids(IntPtr r){var l=new List<IntPtr>();EnumChildWindows(r,(h,p)=>{l.Add(h);return true;},IntPtr.Zero);return l;}
  public static List<IntPtr> Tops(int pid){var l=new List<IntPtr>();EnumWindows((h,p)=>{int q;GetWindowThreadProcessId(h,out q);if(q==pid)l.Add(h);return true;},IntPtr.Zero);return l;}
  public static string Cls(IntPtr h){var s=new StringBuilder(256);GetClassName(h,s,256);return s.ToString();}
  public static string WTxt(IntPtr h){var s=new StringBuilder(1024);GetWindowText(h,s,1024);return s.ToString();}
  public static int Id(IntPtr h){return GetDlgCtrlID(h);}
  public static void SetTxt(IntPtr h,string v){SendMsgStr(h,0x000C,IntPtr.Zero,v);}
  public static void Cmd(IntPtr p,int id,IntPtr c){SendMsg(p,0x0111,(IntPtr)id,c);}
  public static void OffScreen(IntPtr h){ShowWindow(h,1);SetWindowPos(h,IntPtr.Zero,-32000,-32000,0,0,0x0001|0x0010);}
  // 최상위 메뉴에서 라벨이 맞는 항목의 명령 ID 를 찾는다
  public static int MenuId(IntPtr h,string want){
    IntPtr m=GetMenu(h); if(m==IntPtr.Zero) return -1;
    int n=GetMenuItemCount(m);
    for(int i=0;i<n;i++){ var s=new StringBuilder(256); GetMenuStringA(m,i,s,256,0x400);
      if(s.ToString().Replace("&","").Trim().ToLower()==want.ToLower()) return GetMenuItemID(m,i); }
    return -1; }
}
'@
Add-Type -TypeDefinition $sig -Language CSharp

$exe = Join-Path $EpiDir "MPBPNT.exe"
if (-not (Test-Path $exe)) { throw "MPBPNT.exe 를 찾을 수 없다: $exe" }

$results = @()
foreach ($t in $TARGETS) {
  $proc = Start-Process -FilePath $exe -WorkingDirectory $EpiDir -PassThru -WindowStyle Minimized
  try {
    Start-Sleep -Seconds 4
    $proc.Refresh()
    $main = $proc.MainWindowHandle
    if ($main -eq 0) { throw "$($t.key): 창을 찾지 못함" }
    [Epi]::OffScreen($main)

    $kids = [Epi]::Kids($main)
    $edit = @($kids | Where-Object { [Epi]::Cls($_) -eq "Edit" })[0]
    $calc = @($kids | Where-Object { [Epi]::Id($_) -eq 2004 })[0]
    [Epi]::SetTxt($edit, $t.smiles)
    [Epi]::Cmd($main, 2004, $calc)
    Start-Sleep -Seconds 5

    $res = $null
    foreach ($w in [Epi]::Tops($proc.Id)) {
      if ([Epi]::WTxt($w) -like "*Result*") { $res = $w; break }
    }
    if ($null -eq $res) { throw "$($t.key): 결과 창이 뜨지 않음" }
    [Epi]::OffScreen($res)

    $copyId = [Epi]::MenuId($res, "Copy")
    if ($copyId -lt 0) { throw "$($t.key): Copy 메뉴를 찾지 못함" }
    # 클립보드에 표식을 넣고, 프로그램이 덮어쓸 때까지 기다린다
    $text = $null
    for ($try = 1; $try -le 3 -and -not $text; $try++) {
      Set-Clipboard -Value "__EPI_EMPTY__"
      Start-Sleep -Milliseconds 400
      [Epi]::Cmd($res, $copyId, [IntPtr]::Zero)
      for ($w = 0; $w -lt 20; $w++) {
        Start-Sleep -Milliseconds 500
        $c = Get-Clipboard -Raw
        # 길이만 보면 안 된다. 돌아가는 동안 사람이나 다른 프로그램이 무엇을 복사하면
        # 그 글이 결과로 저장된다. 실제로 2026-12-19 실행에서 두 물질의 결과 자리에
        # 브라우저 주소와 채팅 문장이 들어갔다. 이 프로그램의 출력에만 있는 머리글이
        # 보일 때만 받는다.
        #
        # 보낸 SMILES 와 글자까지 같은지는 보지 않는다. EPI Suite 는 고리 번호를 다시
        # 매겨 돌려주기 때문이다 (보티옥세틴: 보낸 ...Sc2ccccc2N2... → 받은 ...Sc3ccccc3N2...).
        # 직전 물질의 결과가 남아 통과하는 일은 매번 __EPI_EMPTY__ 를 새로 넣어 막는다.
        if ($c -and $c -notlike "*__EPI_EMPTY__*" -and $c -like "*MPBPWIN*") { $text = $c; break }
      }
    }
    if (-not $text) { throw "$($t.key): EPI Suite 출력을 받지 못함 (MPBPWIN 머리글 없음)" }

    $results += [pscustomobject]@{
      key = $t.key; smiles = $t.smiles; name = $t.name; used_as = $t.used; raw = $text
    }
    Write-Output "[OK] $($t.name)  ($($text.Length) 자)"
  }
  catch {
    Write-Output "[FAIL] $($t.name) : $($_.Exception.Message)"
    $results += [pscustomobject]@{
      key = $t.key; smiles = $t.smiles; name = $t.name; used_as = $t.used
      raw = $null; error = $_.Exception.Message
    }
  }
  finally {
    Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
  }
}

$payload = [pscustomobject]@{
  tool    = "EPI Suite v4.11 - MPBPWIN v1.43 (MPBPNT.exe)"
  source  = "US EPA episetup_v411_3.exe (sha256 9b1f39d38d2daa5ebc539eccd87acac9d6d12f2a13a67aecb3a8e2d39dfe1b91)"
  epi_dir = $EpiDir
  run_at  = (Get-Date).ToString("s")
  note    = "GUI 전용 프로그램이라 창 제어로 실행했다. 결과 본문은 프로그램의 [Copy] 출력 그대로다."
  results = $results
}
$dir = Split-Path -Parent $Out
if (-not (Test-Path $dir)) { New-Item -ItemType Directory -Force $dir | Out-Null }

# -Only 로 일부만 돌렸으면 이미 받아 둔 결과를 잃지 않게 합친다.
# 이번에 돌린 key 는 새 값으로 바꾸고, 나머지는 그대로 둔다.
if ($Only.Count -gt 0 -and (Test-Path $Out)) {
  $prev = Get-Content -Raw -Path $Out | ConvertFrom-Json
  $fresh = @{}
  foreach ($r in $results) { $fresh[$r.key] = $true }
  $kept = @($prev.results | Where-Object { -not $fresh.ContainsKey($_.key) })
  $payload.results = @($kept + $results)
  Write-Output "이전 결과 $($kept.Count) 종을 유지하고 $($results.Count) 종을 새로 넣었다."
}
$payload | ConvertTo-Json -Depth 6 | Out-File -FilePath $Out -Encoding utf8
Write-Output "저장: $Out"
