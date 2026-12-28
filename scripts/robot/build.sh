#!/bin/bash
# Runs inside the image g1-deploy-dev: compiles the dance program and the switch program into /out/bin.
set -euo pipefail
SDK=/sonic/thirdparty/unitree_sdk2 ARCH=$(uname -m)
mkdir -p /out/bin /out/lib
cp -L "$SDK"/thirdparty/lib/"$ARCH"/libdds*.so* /out/lib/
FLAGS=(-std=c++20 -O2 -I"$SDK/include" -I"$SDK/thirdparty/include" -I"$SDK/thirdparty/include/ddscxx"
  -I/opt/onnxruntime/include -I/usr/include/eigen3)
LIBS=("$SDK/lib/$ARCH/libunitree_sdk2.a" -L"$SDK/thirdparty/lib/$ARCH" -lddscxx -lddsc -lpthread -lrt
  -Wl,-rpath,/app/lib:/opt/onnxruntime/lib)
g++ "${FLAGS[@]}" /src/dance.cpp -o /out/bin/dance.new "${LIBS[@]}" -L/opt/onnxruntime/lib -lonnxruntime
g++ "${FLAGS[@]}" /switch/sonic_switch.cpp -o /out/bin/sonic_switch.new "${LIBS[@]}"
mv /out/bin/dance.new /out/bin/dance
mv /out/bin/sonic_switch.new /out/bin/sonic_switch
echo built
