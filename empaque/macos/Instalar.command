#!/bin/bash
# Primera instalación en macOS. Lo abre «Instalar en Mac.html» o la aplicación.
cd "$(dirname "$0")" || exit 1
ROOT="$(pwd)"
APP="$ROOT/app"

echo "=============================================="
echo " Consolidado de Humanidades — instalación Mac"
echo "=============================================="
echo

if command -v xattr >/dev/null 2>&1; then
  xattr -cr "$ROOT" 2>/dev/null || true
fi

if [ ! -d "$APP" ] || [ ! -f "$APP/main.py" ]; then
  echo "No se encontró la carpeta app junto a este instalador."
  echo "Deje este archivo, la aplicación y la carpeta app en el mismo sitio."
  echo
  osascript -e 'display dialog "No se encontró la carpeta app junto al instalador. Extraiga el ZIP completo y no separe sus archivos." buttons {"Entendido"} with title "Consolidado de Humanidades" with icon caution' >/dev/null 2>&1 || true
  read -r -p "Pulse Intro para cerrar…"
  exit 1
fi

es_python_ok() {
  "$1" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)' 2>/dev/null
}

buscar_python() {
  PYTHON=""
  local c
  shopt -s nullglob
  local candidatos=(
    python3.14 python3.13 python3.12 python3.11
    /Library/Frameworks/Python.framework/Versions/Current/bin/python3
    /Library/Frameworks/Python.framework/Versions/*/bin/python3
    /usr/local/bin/python3
    /opt/homebrew/bin/python3
    python3
  )
  for c in "${candidatos[@]}"; do
    if { command -v "$c" >/dev/null 2>&1 || [ -x "$c" ]; } && es_python_ok "$c"; then
      PYTHON="$c"
      return 0
    fi
  done
  return 1
}

instalar_python_oficial() {
  local resp url pagina pkg
  resp=$(osascript -e 'display dialog "Esta Mac no tiene Python 3.11 o superior.

Se puede descargar el instalador oficial de python.org. macOS pedirá su contraseña." buttons {"Ahora no", "Instalar Python"} default button "Instalar Python" with title "Consolidado de Humanidades"' 2>/dev/null) || return 1
  case "$resp" in
    *"Instalar Python"*) ;;
    *) return 1 ;;
  esac

  echo "Buscando el instalador oficial de Python…"
  pagina=$(curl -fsSL "https://www.python.org/downloads/macos/" || true)
  url=$(printf '%s\n' "$pagina" | grep -oE '/ftp/python/[0-9]+\.[0-9]+\.[0-9]+/python-[0-9]+\.[0-9]+\.[0-9]+-macos(11|13)\.pkg' | head -1)
  if [ -z "$url" ]; then
    echo "No se encontró el instalador en python.org."
    open "https://www.python.org/downloads/macos/" 2>/dev/null || true
    return 1
  fi
  url="https://www.python.org${url}"
  pkg="/tmp/Python-Consolidado.pkg"
  echo "Descargando $url"
  if ! curl -fL --retry 2 -o "$pkg" "$url"; then
    echo "No se pudo descargar Python."
    open "https://www.python.org/downloads/macos/" 2>/dev/null || true
    return 1
  fi
  echo "Instalando Python (macOS pedirá la contraseña)…"
  osascript -e 'do shell script "installer -pkg /tmp/Python-Consolidado.pkg -target /" with administrator privileges' || return 1
  rm -f "$pkg"
  return 0
}

if ! buscar_python; then
  if ! instalar_python_oficial || ! buscar_python; then
    echo "Hace falta Python 3.11 o superior."
    echo "Instálelo desde https://www.python.org/downloads/macos/ y vuelva a abrir este instalador."
    open "https://www.python.org/downloads/macos/" 2>/dev/null || true
    read -r -p "Pulse Intro para cerrar…"
    exit 1
  fi
fi

echo "Python: $PYTHON ($("$PYTHON" -c 'import sys; print(".".join(map(str, sys.version_info[:3])))'))"
echo "Creando entorno en app/.venv …"
"$PYTHON" -m venv "$APP/.venv"
VENV_PY="$APP/.venv/bin/python"
if [ ! -x "$VENV_PY" ]; then
  echo "No se pudo crear el entorno virtual."
  read -r -p "Pulse Intro para cerrar…"
  exit 1
fi

echo "Instalando dependencias (puede tardar unos minutos)…"
"$VENV_PY" -m pip install -U pip
REQ="$APP/.requirements-mac.txt"
grep -vi pyinstaller "$APP/requirements.txt" > "$REQ"
if ! "$VENV_PY" -m pip install -r "$REQ"; then
  rm -f "$REQ"
  echo "No se pudieron instalar las dependencias. Revise la conexión a internet."
  read -r -p "Pulse Intro para cerrar…"
  exit 1
fi
rm -f "$REQ"

chmod +x "$ROOT/Abrir.command" 2>/dev/null || true
chmod +x "$ROOT/Instalar.command" 2>/dev/null || true
LAUNCHER="$ROOT/Consolidado Humanidades.app/Contents/MacOS/ConsolidadoHumanidades"
if [ -f "$LAUNCHER" ]; then
  chmod +x "$LAUNCHER"
fi

echo
echo "Instalación lista."
echo "Usuario inicial: admin / admin"
echo "Las próximas veces abra «Consolidado Humanidades»."
osascript -e 'display dialog "Instalación lista. Se abrirá la aplicación.

Usuario: admin
Clave: admin

Las próximas veces haga doble clic en Consolidado Humanidades." buttons {"Abrir"} default button 1 with title "Consolidado de Humanidades"' >/dev/null 2>&1 || true
if [ -d "$ROOT/Consolidado Humanidades.app" ]; then
  open "$ROOT/Consolidado Humanidades.app"
else
  /bin/bash "$ROOT/Abrir.command"
fi
