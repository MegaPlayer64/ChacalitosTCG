[app]
title = Chacalitos TCG
package.name = chacalitostcg
package.domain = org.chacalitos
source.dir = .
source.include_exts = py,png,jpg,jpeg,kv,atlas,csv,json,ogg,wav,ttf
source.exclude_dirs = tests,__pycache__,.git,.venv,venv,server/deploy,logs,bin,build,dist,packaging,.buildozer
source.exclude_patterns = test_*.py,*.bat,*.sh,*.md,*.spec
version = 0.2.1

# Dependencias para Android (Python-for-Android)
requirements = python3,kivy==2.3.1,filetype,requests,urllib3,idna,charset-normalizer,websockets,pyjwt,certifi,openssl

# Orientación horizontal fija para el tablero 6x5
orientation = landscape
fullscreen = 1

# Icono y pantalla de carga
icon.filename = %(source.dir)s/src/images/app_icon.png

# Permisos Android
android.permissions = INTERNET,ACCESS_NETWORK_STATE

# API levels y arquitectura (arm64-v8a recomendado para beta; agrega armeabi-v7a si hay equipos 32-bit)
android.api = 33
android.minapi = 24
android.archs = arm64-v8a
android.ndk = 25b
p4a.branch = v2024.01.21
android.allow_backup = True
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1
build_dir = /home/dantemedrano/.buildozer_chacalitos
