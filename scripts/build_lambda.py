
import sys
import shutil
import subprocess

from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED


ROOT = Path(__file__).resolve().parents[1]

BUILD_DIRECTORY = ROOT / "build" / "lambda"

DIST_DIRECTORY = ROOT / "dist"

ZIP_PATH = DIST_DIRECTORY / "cloudimage-processor.zip"


def build_lambda():

    print("CloudImage - Lambda Build")

    if BUILD_DIRECTORY.exists():
        shutil.rmtree(BUILD_DIRECTORY)

    BUILD_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True
    )

    DIST_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True
    )

    print("Installing Linux dependencies...")

    subprocess.run(
        [
            sys.executable,
            "-m",
            "pip",
            "install",
            "-r",
            str(ROOT / "requirements.txt"),
            "--platform",
            "manylinux_2_28_x86_64",
            "--platform",
            "manylinux2014_x86_64",
            "--implementation",
            "cp",
            "--python-version",
            "3.13",
            "--abi",
            "cp313",
            "--only-binary=:all:",
            "--no-compile",
            "--target",
            str(BUILD_DIRECTORY)
        ],
        check=True
    )

    print("Copying backend source code...")

    shutil.copytree(
        ROOT / "backend",
        BUILD_DIRECTORY / "backend",
        ignore=shutil.ignore_patterns(
            "__pycache__",
            "*.pyc"
        )
    )

    print("Creating deployment package...")

    with ZipFile(
        ZIP_PATH,
        "w",
        compression=ZIP_DEFLATED
    ) as archive:

        for file in sorted(BUILD_DIRECTORY.rglob("*")):

            if file.is_file():

                archive.write(
                    file,
                    file.relative_to(BUILD_DIRECTORY)
                )

    size_mb = ZIP_PATH.stat().st_size / (1024 ** 2)

    print("Build completed successfully")
    print(f"Package: {ZIP_PATH}")
    print(f"Package size: {size_mb:.2f} MiB")


if __name__ == "__main__":
    build_lambda()
