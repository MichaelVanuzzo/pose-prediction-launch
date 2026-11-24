# pose_prediction_launch

ROS 2 launch files and configuration for the [**RT-HMP**](https://github.com/MichaelVanuzzo/rt-hmp) (Real-Time Human Motion Prediction) pipeline.

This package connects the Xsens-to-SMPL pose adaptation nodes (`rt_hmp_interfaces`), the real-time motion predictor (`rt_human_motion_predictor`), and optional per-frame skeleton publishing and RViz visualization (`hiros_skeleton_publisher`, `hiros_skeleton_visualizer`).

## Dependencies

- ROS 2 (tested with Humble and Jazzy)
- `rt_hmp_interfaces`
- `rt_human_motion_predictor`
- `hiros_skeleton_publisher` (from `pose-estimation`)
- `hiros_skeleton_visualizer` (from `pose-estimation`)

## Usage

### 1. Xsens-to-SMPL Pose Adaptation

Converts incoming Xsens MVN skeletons (`/pose_estimation/xsens/mvn/suit<N>/skeleton`) into SMPL poses (`/pose_estimation/xsens2smpl/human_pose` and `/pose_estimation/xsens2smpl/skeleton`), optionally launching the calibration corrector (`xsens2smplCorrector`) and the RViz marker visualizer:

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

### 2. Real-Time Motion Prediction

Launches the selected motion prediction model under the `pose_prediction` namespace, subscribing to `/pose_estimation/xsens2smpl/human_pose` and publishing predicted skeletons to `/pose_prediction/skeleton_group`:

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
