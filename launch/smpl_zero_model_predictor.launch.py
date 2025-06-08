import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, GroupAction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import PushRosNamespace
from launch.launch_description_sources import PythonLaunchDescriptionSource


def generate_launch_description():
    ld = LaunchDescription()

    model = "ZERO"
    config_file_path = "/home/vanuzzo/experiment_rt_ws/src/rt_hmp_utils/rt_hmp_utils/hmp_processors/ZERO/config_amass.yaml"

    declare_namespace_arg = DeclareLaunchArgument("namespace", default_value="pose_prediction", description="Namespace for the node")
    ld.add_action(declare_namespace_arg)
    namespace = LaunchConfiguration("namespace")

    declare_human_pose_input_topic_arg = DeclareLaunchArgument("human_pose_input_topic", description="Input topic for human pose")
    ld.add_action(declare_human_pose_input_topic_arg)
    human_pose_input_topic = LaunchConfiguration("human_pose_input_topic")

    declare_predicted_skeletons_output_topic_arg = DeclareLaunchArgument(
        "predicted_skeletons_output_topic", default_value="skeleton_group", description="Output topic for predicted skeletons"
    )
    ld.add_action(declare_predicted_skeletons_output_topic_arg)
    predicted_skeletons_output_topic = LaunchConfiguration("predicted_skeletons_output_topic")

    declare_predicted_human_pose_sequence_output_topic_arg = DeclareLaunchArgument(
        "predicted_human_pose_sequence_output_topic",
        default_value="",
        description="Output topic for predicted human pose sequence, if empty, it will not be published",
    )
    ld.add_action(declare_predicted_human_pose_sequence_output_topic_arg)
    predicted_human_pose_sequence_output_topic = LaunchConfiguration("predicted_human_pose_sequence_output_topic")

    predictor = GroupAction(
        actions=[
            PushRosNamespace(namespace),
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource(os.path.join(get_package_share_directory("rt_human_motion_predictor"), "launch", "predictor.launch.py")),
                launch_arguments={
                    "model": model,
                    "config_file_path": config_file_path,
                    "human_pose_input_topic": human_pose_input_topic,
                    "predicted_skeletons_output_topic": predicted_skeletons_output_topic,
                    "predicted_human_pose_sequence_output_topic": predicted_human_pose_sequence_output_topic,
                }.items(),
            ),
        ],
    )

    ld.add_action(predictor)

    return ld
