from distutils.core import setup
from setuptools import find_packages

setup(
    name='weatherops-common',
    version='1.0.0',
    description='Shared models and utilities for WeatherOps platform',
    author='WeatherOps Team',
    packages=find_packages(),
    install_requires=[
        'pydantic>=1.10,<2.0',
        'python-dateutil>=2.8',
        'structlog>=19.2',
    ],
    extras_require={
        'dev': [
            'pytest>=4.6',
            'pytest-cov>=2.7',
        ]
    },
    python_requires='>=3.7',
)
