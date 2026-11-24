from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.actions import IncludeLaunchDescription
from launch.actions import OpaqueFunction
from launch.conditions import IfCondition
from launch_ros.descriptions import ParameterValue
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
import yaml
import os


def generate_launch_description():
    ld = LaunchDescription()

    namespace = "pose_prediction"

    declare_processor_launch_file_arg = DeclareLaunchArgument("processor_launch_file", description="Name of the processor launch file")
    ld.add_action(declare_processor_launch_file_arg)
    processor_launch_file = LaunchConfiguration("processor_launch_file")

    declare_config_file_path_arg = DeclareLaunchArgument(
        "config_file_path",
        default_value="",
        description="Optional override path to the model YAML config file (uses the processor launch default if empty)",
    )
    ld.add_action(declare_config_file_path_arg)

    declare_visualize_arg = DeclareLaunchArgument(
        "visualize",
        default_value="true",
        description="Enable per-frame skeleton publishing and RViz marker visualization",
        choices=["true", "false"],
    )
    ld.add_action(declare_visualize_arg)
    visualize = LaunchConfiguration("visualize")

    declare_use_sim_time_arg = DeclareLaunchArgument(
        "use_sim_time",
        default_value="false",
        description="Use simulation (bag) clock if true",
    )
    ld.add_action(declare_use_sim_time_arg)
    use_sim_time = LaunchConfiguration("use_sim_time")

    declare_timing_log_dir_arg = DeclareLaunchArgument(
        "timing_log_dir",
        default_value="",
        description="Optional directory for timing CSV/NPZ logs (disabled if empty)",
    )
    ld.add_action(declare_timing_log_dir_arg)
    timing_log_dir = LaunchConfiguration("timing_log_dir")

    prediction_frames_yaml_path = os.path.join(
        get_package_share_directory("pose_prediction_launch"),
        "config",
        "prediction_frames.yaml",
    )

    with open(prediction_frames_yaml_path, "r") as file:
        prediction_frames_data = yaml.safe_load(file)
        prediction_frames = prediction_frames_data.get("prediction_frames", [])

    print(f"Prediction frames loaded from YAML: {prediction_frames}")

    def _launch_predictor(context):
        launch_args = {
            "namespace": namespace,
            "human_pose_input_topic": "/pose_estimation/xsens2smpl/human_pose",
            "predicted_skeletons_output_topic": "skeleton_group",
            "predicted_human_pose_sequence_output_topic": "",
            "timing_log_dir": timing_log_dir,
            "use_sim_time": use_sim_time,
        }
        custom_config = LaunchConfiguration("config_file_path").perform(context)
        if custom_config:
            launch_args["config_file_path"] = custom_config
        return [
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource(
                    [
                        get_package_share_directory("pose_prediction_launch"),
                        "/launch/",
                        processor_launch_file,
                        ".launch.py",
                    ]
                ),
                launch_arguments=launch_args.items(),
            )
        ]

    predictor = OpaqueFunction(function=_launch_predictor)

    skeleton_publishers = []
    skeleton_visualizers = []
    for idx in prediction_frames:
        skeleton_publishers.append(
            Node(
                package="hiros_skeleton_publisher",
                executable="hiros_skeleton_publisher",
                name="skeleton_publisher_" + str(idx),
                namespace=namespace,
                output="screen",
                parameters=[
                    {"input_topic": "skeleton_group"},
                    {"output_topic": f"skeleton_{idx}"},
                    {"criterion": "match_id"},
                    {"frame": ""},
                    {"id": 1000 + int(idx)},
                    {"idx": -1},
                    {
                        "ids": [
                            -1,
                        ]
                    },
                    {"publish_tfs": True},
                    {"skeleton_id": 1000 + idx},
                    {"use_sim_time": ParameterValue(use_sim_time, value_type=bool)},
                ],
                condition=IfCondition(visualize),
            )
        )
        skeleton_visualizers.append(
            Node(
                package="hiros_skeleton_visualizer",
                executable="hiros_skeleton_visualizer",
                name="skeleton_visualizer_prediction" + str(idx),
                namespace=namespace,
                output="screen",
                emulate_tty=True,
                parameters=[
                    {"input_topic": f"skeleton_{idx}"},
                    {"output_topic": f"skeleton_{idx}/markers"},
                    {"publish_tfs": False},
                    {"seed": 0},
                    {"lifetime": 1.0},
                    {"alpha": 1.0},
                    {"use_sim_time": ParameterValue(use_sim_time, value_type=bool)},
                ],
                condition=IfCondition(visualize),
            )
        )

    ld.add_action(predictor)
    for skeleton_publisher in skeleton_publishers:
        ld.add_action(skeleton_publisher)
    for skeleton_visualizer in skeleton_visualizers:
        ld.add_action(skeleton_visualizer)

    return ld
