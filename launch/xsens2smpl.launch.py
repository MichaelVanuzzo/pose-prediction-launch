import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch.conditions import IfCondition


def generate_launch_description():

    ld = LaunchDescription()

    declare_visualize_arg = DeclareLaunchArgument("visualize", default_value="true", description="Enable visualization", choices=["true", "false"])
    ld.add_action(declare_visualize_arg)
    visualize = LaunchConfiguration("visualize")

    declare_suit_number_arg = DeclareLaunchArgument("suit_number", default_value="0", description="Suit number for xsens MVN")
    ld.add_action(declare_suit_number_arg)
    suit_number = LaunchConfiguration("suit_number")

    xsens_package_directory = get_package_share_directory("rt_hmp_interfaces")
    mvn2smpl_mapping_file_path = os.path.join(xsens_package_directory, "config", "mvn2smpl_mapping.yaml")

    xsens2smplCorrector = Node(
        package="rt_hmp_interfaces",
        executable="xsens2smplCorrector",
        name="xsens2smplCorrector",
        namespace="pose_estimation",
        output="screen",
        parameters=[
            {"input_mvn_skeleton_topic": "xsens/mvn/suit0/skeleton"},
            {"mvn2smpl_mapping_file_path": mvn2smpl_mapping_file_path},
            {"listening_duration_seconds": 2.0},
            {"correction_service_name": "start_computing_correction"},
            {"correction_links_markers_topic": "correction_links_markers"},
            {"correction_factor_topic": "correction_factor"},
        ],
    )

    xsens2smpl = Node(
        package="rt_hmp_interfaces",
        executable="xsens2smpl",
        name="xsens2smpl",
        namespace="pose_estimation",
        output="screen",
        parameters=[
            {"input_mvn_skeleton_topic": ["xsens/mvn/suit", suit_number, "/skeleton"]},
            {"output_human_pose_topic": "xsens2smpl/human_pose"},
            {"output_smpl_skeleton_topic": "xsens2smpl/skeleton"},
            {"skeleton_id": 100},  # TODO: add suit number to skeleton_id
            {"publish_smpl_skeleton_tfs": True},
            {"mvn2smpl_mapping_file_path": mvn2smpl_mapping_file_path},
            {"correction_factor_topic": "correction_factor"},
        ],
    )

    smpl_skeleton_visualizer = Node(
        package="hiros_skeleton_visualizer",
        executable="hiros_skeleton_visualizer",
        name="skeleton_visualizer_xsens2smpl",
        namespace="pose_estimation",
        output="screen",
        emulate_tty=True,
        parameters=[
            {"input_topic": "xsens2smpl/skeleton"},
            {"output_topic": "xsens2smpl/skeleton/markers"},
            {"publish_tfs": False},
            {"seed": 0},
            {"lifetime": 1.0},
            {"alpha": 1.0},
        ],
        condition=IfCondition(visualize),
    )

    ld.add_action(xsens2smplCorrector)
    ld.add_action(xsens2smpl)
    ld.add_action(smpl_skeleton_visualizer)

    return ld
