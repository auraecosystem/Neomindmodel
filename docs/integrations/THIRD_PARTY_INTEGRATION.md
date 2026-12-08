# Third-Party Integration Baseline

**Project:** NeoMind / Neurobot  
**Target branch:** `integration/third-party-baseline`  
**Status:** Audit recorded; runtime integrations remain gated on platform and safety verification.

## Scope and ownership

This repository remains the integration target and source of truth. Third-party libraries may be installed as dependencies or selectively incorporated after review. External repositories, services, and vendor projects must not be modified, mirrored, or automatically synchronized.

No third-party source files have been copied into this repository in this baseline change.

## Repository evidence reviewed

The audit reviewed the current `main` tree and these files:

- `requirements.txt`
- `Dockerfile`, `Dockerfile.jetson`, `Dockerfile.ros2`, `Docker-compose.yml`
- `.github/workflows/ci.yml`, `.github/workflows/python-package-conda.yml`
- `ros2/nodes/lidar_node.py`, `ros2/nodes/motor_node.py`, `ros2/nodes/swarm_node.py`
- `sensors/models/ann_model.py`, `sensors/models/snn_model.py`
- `sensors/actuators/motor_controller.py`, `sensors/lidar_reader.py`, `swarm/mqtt_comm.py`

The repository currently lists NumPy, OpenCV, scikit-learn, PyYAML, Nengo, pySerial, Paho MQTT, PyTorch, torchvision, torchaudio, matplotlib, Pillow, and ruamel.yaml in its root requirements file. The ROS 2 nodes import `rclpy`, `sensor_msgs`, and `std_msgs`, but a ROS package manifest and colcon package metadata were not found in the inspected tree.

## Dependency decisions

| Component | Intended boundary | License / distribution note | Decision |
|---|---|---|---|
| ROS 2 Humble | Robot node lifecycle, topics, messages, launch | Install ROS packages from the ROS distribution; use `package.xml` and rosdep for system dependencies. Keep the Python interpreter compatible with the ROS binary build. | **Adopt as the robotics middleware baseline**, subject to confirming Ubuntu/ROS deployment target. |
| OpenCV | Camera capture and image preprocessing | OpenCV 4.5.0+ is Apache-2.0; older releases use BSD-3-Clause. | **Retain as optional vision dependency**; use the headless wheel for server/container workloads. |
| PyTorch + torchvision | Trainable ANN/CNN and model experimentation | PyTorch and torchvision declare BSD-3-Clause for their main projects; bundled components may have additional notices/licenses. | **Retain as optional ML runtime**; select CPU/CUDA/Jetson wheels only after target hardware and OS are fixed. |
| Eclipse Paho MQTT | Optional swarm telemetry and messaging | Python client is dual-licensed EPL-2.0 OR BSD-3-Clause. | **Retain as optional transport**; require configured broker, authentication, TLS, reconnect policy, and bounded payloads. |
| Nengo | SNN research and simulation | License/version not confirmed in this audit. | **Hold** until exact release and license metadata are verified. |
| pySerial | Local serial transport | Exact installed release/license not confirmed in this audit. | **Hold hardware activation** until version, device permissions, and serial protocol are verified. |

No version pins are introduced in this audit-only change. A lock or constraints file must be generated against a selected Python version, ROS distribution, and hardware target rather than guessing a cross-platform set.

## Integration blockers found

1. **LiDAR is simulated:** `ros2/nodes/lidar_node.py` publishes random values and does not populate the complete scan metadata. It must not be treated as a physical sensor driver.
2. **Motor path is unsafe for hardware:** `ros2/nodes/motor_node.py` opens `/dev/ttyUSB0` at module import and forwards arbitrary strings to serial. A validated command schema, explicit arming, emergency-stop path, watchdog, timeout, and hardware-independent test suite are prerequisites.
3. **Swarm configuration is embedded:** MQTT broker address and client identity are hard-coded. Move configuration to environment/configuration, require authenticated TLS for non-local deployment, and avoid publishing raw unbounded sensor payloads.
4. **ANN/SNN are placeholders:** current forward methods are deterministic arithmetic placeholders, not trained networks or a functional spiking simulator.
5. **ROS packaging is incomplete:** ROS imports exist, but no verified `package.xml`/ament package metadata was found for these nodes. Do not install `rclpy` from PyPI as a substitute for the ROS distribution packages.
6. **Build failures can be hidden:** Docker and CI commands use `|| true` around package installation, editable installation, linting, simulation, and tests. These must be removed in a dedicated CI-hardening change after the real package/test commands are established.
7. **Compose credentials are unsafe:** `Docker-compose.yml` contains default administrative/database credentials. Do not deploy this compose configuration as-is; replace secrets with required environment variables or secret mounts before any network exposure.
8. **Hardware target is unresolved:** ROS 2 Humble/Jammy, the Jetson L4T base image, and generic Ubuntu containers cannot be assumed to share a compatible Python/OS/GPU stack.

## Required integration sequence

1. Confirm target deployment: Ubuntu version, ROS 2 distribution, Python version, CPU/GPU/Jetson model, and sensor/motor interface.
2. Add a proper ament package manifest and package entry points for the existing ROS nodes; declare ROS dependencies using package metadata/rosdep.
3. Introduce a hardware-independent safety layer before the motor serial writer. Default state must be disarmed; invalid, stale, non-finite, out-of-range, or unauthenticated commands must be rejected.
4. Replace mock sensor publishers with explicit simulation adapters and separately implemented physical drivers. Simulation must be clearly named and never selected silently for hardware runs.
5. Isolate optional dependencies into install groups and pin compatible versions for the chosen target.
6. Add deterministic unit tests and CI that fails on installation, lint, or test errors.
7. Enable real hardware only after bench tests, emergency-stop validation, and operator-controlled arming.

## Acceptance criteria

- No third-party repository is modified, mirrored, or added as a Git submodule.
- Every direct dependency has a recorded version, license identifier, and installation source before release.
- ROS dependencies resolve through the selected ROS distribution.
- Importing modules does not open devices or connect to networks.
- Simulation and physical hardware paths are explicit and mutually distinguishable.
- Motor output is disabled by default and guarded by a tested safety policy.
- CI reports failures instead of suppressing them.
- Tests pass in the selected target environment before deployment is claimed.

## Source references used for this audit

- ROS 2 Humble Python package guidance: https://docs.ros.org/en/humble/How-To-Guides/Using-Python-Packages.html
- OpenCV license by release: https://opencv.org/license/
- PyTorch project license metadata: https://github.com/pytorch/pytorch/blob/main/pyproject.toml
- torchvision license: https://github.com/pytorch/vision/blob/main/LICENSE
- Eclipse Paho Python project and supported Python versions: https://github.com/eclipse-paho/paho.mqtt.python
- Eclipse Paho Python license: https://github.com/eclipse-paho/paho.mqtt.python/blob/master/pyproject.toml

This document records an audit and integration gate. It does not claim that physical sensors, motors, model training, swarm networking, or runtime tests have been completed.
