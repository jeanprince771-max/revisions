# Petit serveur local pour Trouve Solution : sert index.html sur http://localhost:8766
# (Chrome autorise la reconnaissance vocale sur localhost, pas toujours sur file://)
$port = 8766
$dossier = Split-Path -Parent $MyInvocation.MyCommand.Path
$page = [IO.File]::ReadAllBytes((Join-Path $dossier 'index.html'))
$ecoute = New-Object Net.HttpListener
$ecoute.Prefixes.Add("http://localhost:$port/")
try { $ecoute.Start() } catch {
  Write-Host "Le port $port est deja utilise : l'appli tourne peut-etre deja. Ouverture du navigateur..."
  Start-Process "http://localhost:$port/"; Start-Sleep 3; exit
}
Start-Process "http://localhost:$port/"
Write-Host "Trouve Solution tourne sur http://localhost:$port/ - laisse cette fenetre ouverte, ferme-la pour arreter."
while ($ecoute.IsListening) {
  $ctx = $ecoute.GetContext()
  $rep = $ctx.Response
  if ($ctx.Request.Url.AbsolutePath -eq '/' -or $ctx.Request.Url.AbsolutePath -eq '/index.html') {
    $rep.ContentType = 'text/html; charset=utf-8'
    $rep.OutputStream.Write($page, 0, $page.Length)
  } else { $rep.StatusCode = 404 }
  $rep.Close()
}
