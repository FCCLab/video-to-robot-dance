#!/bin/bash
# Runs while the image is built: compiles the three programs into /app.
set -euo pipefail
SDK=/opt/unitree_sdk2 ARCH=$(uname -m)
mkdir -p /app/bin /app/lib
cp -L "$SDK"/thirdparty/lib/"$ARCH"/libdds*.so* /app/lib/
FLAGS=(-std=c++20 -O2 -I"$SDK/include" -I"$SDK/thirdparty/include" -I"$SDK/thirdparty/include/ddscxx"
  -I/opt/onnxruntime/include -I/usr/include/eigen3)
LIBS=("$SDK/lib/$ARCH/libunitree_sdk2.a" -L"$SDK/thirdparty/lib/$ARCH" -lddscxx -lddsc -lpthread -lrt
  -Wl,-rpath,/app/lib:/opt/onnxruntime/lib)
g++ "${FLAGS[@]}" /src/dance.cpp -o /app/bin/dance "${LIBS[@]}" -L/opt/onnxruntime/lib -lonnxruntime
g++ "${FLAGS[@]}" /src/sonic_switch.cpp -o /app/bin/sonic_switch "${LIBS[@]}"
g++ "${FLAGS[@]}" /src/dance_start.cpp -o /app/bin/dance_start "${LIBS[@]}"
