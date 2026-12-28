# The dance programs of the G1 (Jetson: arm64) and, as target "test", the same programs with a simulated robot (any PC).
FROM ubuntu:22.04 AS robot
RUN apt-get update && apt-get install -y --no-install-recommends g++ ca-certificates curl git libeigen3-dev && rm -rf /var/lib/apt/lists/*
RUN case "$(uname -m)" in aarch64) a=aarch64 ;; *) a=x64 ;; esac \
  && mkdir -p /opt/onnxruntime && curl -fsSL "https://github.com/microsoft/onnxruntime/releases/download/v1.16.3/onnxruntime-linux-$a-1.16.3.tgz" \
  | tar xz --strip-components 1 -C /opt/onnxruntime
RUN git init -q /opt/unitree_sdk2 && cd /opt/unitree_sdk2 && git remote add origin https://github.com/unitreerobotics/unitree_sdk2.git \
  && git fetch -q --depth 1 origin be1afa825809fab7b0f1ebd42db6c25a6e080cdb && git checkout -q FETCH_HEAD && rm -rf .git
COPY build.sh *.cpp /src/
RUN bash /src/build.sh
COPY entrypoint.sh /entrypoint.sh
ENTRYPOINT ["/entrypoint.sh"]

FROM robot AS test
RUN apt-get update && apt-get install -y --no-install-recommends python3-pip iproute2 procps && rm -rf /var/lib/apt/lists/*
RUN pip3 install --no-cache-dir mujoco==3.17.0 numpy==2.2.6 onnxruntime==1.23.2 pyyaml cyclonedds==0.10.2 \
  && git clone -q https://github.com/unitreerobotics/unitree_sdk2_python.git /opt/sdk_python \
  && git -C /opt/sdk_python checkout -q 814556d15970dd2ecf1c9984e845ca02ab07e206
ENV PYTHONPATH=/opt/sdk_python:/skill/scripts
