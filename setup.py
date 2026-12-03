from glob import glob
from setuptools import find_packages, setup


package_name = 'atom_interaction'


setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        (
            'share/ament_index/resource_index/packages',
            ['resource/' + package_name],
        ),
        (
            'share/' + package_name,
            ['package.xml'],
        ),
        (
            'share/' + package_name + '/config',
            glob('config/*.yaml'),
        ),
        (
            'share/' + package_name + '/launch',
            glob('launch/*.launch.py'),
        ),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='callmemax16',
    maintainer_email='callmemax16@users.noreply.github.com',
    description='Safe local-LLM Chinese command pipeline for Atom ROS 2',
    license='Apache-2.0',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            (
                'trajectory_executor = '
                'atom_interaction.trajectory_executor:main'
            ),
            (
                'command_parser_node = '
                'atom_interaction.command_parser_node:main'
            ),
            (
                'command_input = '
                'atom_interaction.command_input:main'
            ),
        ],
    },
)
