# Udela z projektu hotovou hru do slozky Hra. Trva nekolik minut, napoprve dele. Hra ani editor pri tom nesmi bezet.
$root = Split-Path (Split-Path $PSCommandPath)
& 'E:\GAMES\UE_5.9\Engine\Build\BatchFiles\RunUAT.bat' BuildCookRun "-project=$root\Yamurath.uproject" -noP4 -utf8output -platform=Win64 -clientconfig=Shipping `
    -build -cook -stage -pak -iostore -compressed -archive "-archivedirectory=$root\Hra" -nodebuginfo -map=/Game/Metin/Maps/Lvl_World
$konec = $LASTEXITCODE
# hrac spousti Game.exe; cestu ke hre ma ten maly spoustec zapsanou v sobe, na jeho jmene nezalezi
if ($konec -eq 0) { Move-Item "$root\Hra\Windows\Yamurath.exe" "$root\Hra\Windows\Game.exe" -Force }
exit $konec
