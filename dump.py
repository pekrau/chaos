"""Dump the files in the local directory as a tarfile to a backup directory.

The following environment variables must be set in the `.env` file.

- CHAOS_LOCAL_DIR: The local directory.
- CHAOS_DUMP_DIR: The backup directory.
"""

import datetime
import os
import pathlib
import tarfile

import dotenv

# This must be done before importing 'constants'.
dotenv.load_dotenv()  # '.env' file exists only on the local machine.

import constants
import utils


def dump(local_dir, dump_dir):
    timer = utils.Timer()
    tarfilepath = pathlib.Path(dump_dir) / f"chaos_{datetime.date.today()}.tgz"
    with tarfile.open(tarfilepath, mode="w:gz") as outfile:
        for dirpath, dirnames, filenames in os.walk(local_dir):
            abspath = pathlib.Path(dirpath)
            relpath = pathlib.Path(dirpath).relative_to(local_dir)
            for filename in filenames:
                outfile.add(
                    abspath.joinpath(filename), arcname=relpath.joinpath(filename)
                )
    print(f"{utils.iso_from_timestamp(tz=None)} Wrote '{tarfilepath}'. {timer}")


if __name__ == "__main__":
    dump(os.environ["CHAOS_LOCAL_DIR"], os.environ["CHAOS_DUMP_DIR"])
