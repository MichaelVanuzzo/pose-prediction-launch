# pose_prediction_launch

ROS 2 launch files and configuration for the [**RT-HMP**](https://github.com/MichaelVanuzzo/rt-hmp) (Real-Time Human Motion Prediction) pipeline.

This package connects the Xsens-to-SMPL pose adaptation and calibration nodes (`rt_hmp_interfaces`), the real-time motion predictor (`rt_human_motion_predictor`), and optional per-frame skeleton publishing and RViz visualization (`hiros_skeleton_publisher`, `hiros_skeleton_visualizer`).

## Dependencies

- ROS 2 (tested with Humble and Jazzy)
- `rt_hmp_interfaces`
- `rt_human_motion_predictor`
- `hiros_skeleton_publisher` (from [`pose-estimation`](https://github.com/MichaelVanuzzo/pose-estimation))
- `hiros_skeleton_visualizer` (from [`pose-estimation`](https://github.com/MichaelVanuzzo/pose-estimation))

## End-to-End Pipeline Workflow

### 1. Start Pose Estimation (or Bag Replay)

Ensure Xsens MVN skeleton messages are being published on `/pose_estimation/xsens/mvn/suit<N>/skeleton` (for example, via [`pose-estimation-launch`](https://github.com/MichaelVanuzzo/pose-estimation-launch) or `ros2 bag play`).

### 2. Launch Xsens-to-SMPL Pose Adaptation

Converts incoming Xsens MVN skeletons (`/pose_estimation/xsens/mvn/suit<N>/skeleton`) into SMPL poses (`/pose_estimation/xsens2smpl/human_pose` and `/pose_estimation/xsens2smpl/skeleton`), optionally launching the anthropometric scale calibrator (`xsens2smplCorrector`) and the RViz marker visualizer:

```bash
ros2 launch pose_prediction_launch xsens2smpl.launch.py
```

#### Arguments (`xsens2smpl.launch.py`)

| Argument | Default | Description |
| :--- | :--- | :--- |
| `visualize` | `true` | Enable RViz skeleton marker visualization (`true` or `false`). |
| `enable_corrector` | `true` | Launch `xsens2smplCorrector` (`true` or `false`). Set to `false` when replaying a bag that already publishes `/pose_estimation/correction_factor`. |
| `suit_number` | `0` | Xsens MVN suit index. |
| `use_sim_time` | `false` | Use simulation / bag clock (`true` or `false`). |
| `timing_log_dir` | `""` | Optional output directory for timing CSV logs (disabled when empty). |

### 3. Launch Real-Time Motion Prediction

Launches the selected motion prediction model under the `/pose_prediction` namespace, subscribing to `/pose_estimation/xsens2smpl/human_pose` and publishing predicted skeletons to `/pose_prediction/skeleton_group`:

```bash
ros2 launch pose_prediction_launch pose_prediction.launch.py \
  processor_launch_file:=smpl_hri_model_predictor
```

To disable per-frame skeleton splitting and RViz visualization (for example, during low-overhead runtime benchmarking):

```bash
ros2 launch pose_prediction_launch pose_prediction.launch.py \
  processor_launch_file:=smpl_hri_model_predictor \
  visualize:=false
```

#### Available Processor Launch Files

| `processor_launch_file` | Model | Default Config File |
| :--- | :--- | :--- |
| `smpl_hri_model_predictor` | `HRI` | `/volume/src/rt_hmp_utils/rt_hmp_utils/hmp_processors/HRI/real_time/config_amass_25.yaml` |
| `smpl_auxformer_model_predictor` | `AUXFORMER` | `/volume/src/rt_hmp_utils/rt_hmp_utils/hmp_processors/AUXFORMER/real_time/config_amass_25.yaml` |
| `smpl_dmgnn_model_predictor` | `DMGNN` | `/volume/src/rt_hmp_utils/rt_hmp_utils/hmp_processors/DMGNN/real_time/config_amass_25.yaml` |
| `smpl_pvred_model_predictor` | `PVRED` | `/volume/src/rt_hmp_utils/rt_hmp_utils/hmp_processors/PVRED/real_time/config_amass_25.yaml` |
| `smpl_zero_model_predictor` | `ZERO` | `/volume/src/rt_hmp_utils/rt_hmp_utils/hmp_processors/ZERO/config_amass.yaml` |

To override the default model YAML configuration file at launch time:

```bash
ros2 launch pose_prediction_launch pose_prediction.launch.py \
  processor_launch_file:=smpl_hri_model_predictor \
  config_file_path:=/path/to/config_amass_25.yaml
```

#### Arguments (`pose_prediction.launch.py`)

| Argument | Default | Description |
| :--- | :--- | :--- |
| `processor_launch_file` | *(required)* | Name (without `.launch.py`) of one of the processor launch files above. |
| `config_file_path` | `""` | Optional override path to the model YAML config file (uses the processor launch default if empty). |
| `visualize` | `true` | Enable per-frame `hiros_skeleton_publisher` and `hiros_skeleton_visualizer` nodes (`true` or `false`). |
| `use_sim_time` | `false` | Use simulation / bag clock (`true` or `false`). |
| `timing_log_dir` | `""` | Optional output directory for timing CSV/NPZ logs (disabled when empty). |

### 4. Trigger Anthropometric Scale Calibration (Required on Live Data)

By default, both `xsens2smpl` and `rt_human_motion_predictor` wait at startup for a scale factor message on `/pose_estimation/correction_factor` (`std_msgs/Float64`, transient local QoS) before publishing converted poses and predictions.

While the subject is tracked by Xsens MVN, trigger the calibration service exposed by `xsens2smplCorrector`:

```bash
ros2 service call /pose_estimation/start_computing_correction std_srvs/srv/Trigger "{}"
```

`xsens2smplCorrector` samples the incoming skeleton for `2.0 s`, computes the Xsens-to-SMPL anthropometric scale factor, and publishes it on `/pose_estimation/correction_factor`, unblocking both `xsens2smpl` and `rt_human_motion_predictor`.

> **Note (Bag Replay):** If you are replaying a ROS 2 bag that already contains `/pose_estimation/correction_factor`, launch with `enable_corrector:=false use_sim_time:=true` (and `use_sim_time:=true` on `pose_prediction.launch.py`) and skip the service call above.

## Key Topics & Services

| Name | Type | Description |
| :--- | :--- | :--- |
| `/pose_estimation/xsens/mvn/suit<N>/skeleton` | `hiros_skeleton_msgs/StampedSkeleton` | Input Xsens MVN skeleton stream. |
| `/pose_estimation/start_computing_correction` | `std_srvs/srv/Trigger` | Service to trigger anthropometric scale calibration (`xsens2smplCorrector`). |
| `/pose_estimation/correction_factor` | `std_msgs/Float64` | Computed Xsens-to-SMPL anthropometric scale factor. |
| `/pose_estimation/xsens2smpl/human_pose` | `rt_hmp_interfaces/HumanPose` | Converted SMPL pose fed into the motion predictor. |
| `/pose_estimation/xsens2smpl/skeleton` | `hiros_skeleton_msgs/StampedSkeleton` | FK-reconstructed SMPL skeleton (and `/markers` when `visualize:=true`). |
| `/pose_prediction/skeleton_group` | `hiros_skeleton_msgs/SkeletonGroup` | Full predicted future skeleton sequence published by the predictor. |
| `/pose_prediction/skeleton_<idx>` | `hiros_skeleton_msgs/StampedSkeleton` | Per-frame predicted skeleton for each index in `config/prediction_frames.yaml` (when `visualize:=true`). |
| `/pose_prediction/skeleton_<idx>/markers` | `visualization_msgs/MarkerArray` | RViz markers for predicted frame `<idx>` (when `visualize:=true`). |

## Configuration & Pre-trained Weights

- `config/prediction_frames.yaml`: list of predicted future frame indices (at 25 fps, index `1` = 40 ms, `25` = 1000 ms) split into individual `/pose_prediction/skeleton_<idx>` and `/pose_prediction/skeleton_<idx>/markers` topics when `visualize:=true`.
- All processor launch files point by default to the YAML configuration templates bundled in `/volume/src/rt_hmp_utils/`. The `ZERO` baseline works out of the box; for learned models (`HRI`, `AUXFORMER`, `DMGNN`, `PVRED`), update the local checkpoint path inside the corresponding YAML file or pass a custom YAML via `config_file_path:=<path>`.

Pre-trained model weights are **not** included in this repository. See the main [**RT-HMP repository**](https://github.com/MichaelVanuzzo/rt-hmp) for instructions on how to request access to the checkpoints used in the paper.

## Citation

If you use this package or the RT-HMP framework, please cite:

```bibtex
@article{vanuzzo2026rthmp,
  title   = {RT-HMP: A Modular and Extensible Framework for Real-Time Human Motion Prediction},
  author  = {Vanuzzo, Michael and Amadio, Fabio and Guidolin, Mattia and Ivaldi, Serena and Reggiani, Monica},
  journal = {IEEE Robotics and Automation Letters},
  volume  = {11},
  number  = {11},
  pages   = {13207--13214},
  month   = {nov},
  year    = {2026},
  doi     = {10.1109/LRA.2026.3737043}
}
```

## License

Apache License 2.0; see [LICENSE](LICENSE).
