"""Script to download all changes in a remote server to a local directory.

The following environment variables must be set in the `.env` file.

- CHAOS_REMOTE_URL: The base URL of the remote server.
- CHAOS_REMOTE_PASSWORD: The password for the remote server.
- CHAOS_LOCAL_DIR: The local directory.
"""

import io
import os
import pathlib
import tarfile

import dotenv

# This must be done before importing 'constants'.
dotenv.load_dotenv()  # '.env' file exists only on the local machine.

import constants
import utils


def sync(remote_url, remote_password, local_dir):
    timer = utils.Timer()
    server = utils.Server(remote_url, remote_password)
    local_dir = pathlib.Path(local_dir)

    # Get the files in the local directory.
    state_filepath = local_dir / constants.STATE_FILE_NAME
    stat = state_filepath.stat()
    local_items = {
        state_filepath.name: dict(
            modified=utils.iso_from_timestamp(stat.st_mtime), size=stat.st_size
        )
    }
    for path in local_dir.iterdir():
        if path.suffix != ".md":
            continue
        stat = path.stat()
        local_items[path.stem] = dict(
            modified=utils.iso_from_timestamp(stat.st_mtime), size=stat.st_size
        )
        try:
            frontmatter, text = utils.split_markdown(path.read_text(encoding="utf-8"))
        except ValueError:
            pass
        else:
            if ext := frontmatter.get("ext"):
                extpath = path.with_suffix(ext)
                if extpath.exists():  # File may not exist due to a previous bug.
                    stat = extpath.stat()
                    local_items[extpath.name] = dict(
                        modified=utils.iso_from_timestamp(stat.st_mtime),
                        size=stat.st_size,
                    )

    # Determine the set of files to download.
    # Files existing in remote, but not in local, or differing in local.
    remote_items = server.get("/api/all")
    download_items = list()
    for name, info in remote_items.items():
        modified = info["modified"]
        size = info["size"]
        if (
            (name not in local_items)
            or (local_items[name]["modified"] != modified)
            or (local_items[name]["size"] != size)
        ):
            download_items.append(name)

    if download_items:
        content = server.post("/api/download", dict(items=download_items), as_content=True)
        if not content:
            raise IOError("empty TGZ file from remote")
        try:
            tf = tarfile.open(fileobj=io.BytesIO(content), mode="r:gz")
            tf.extractall(path=local_dir)
        except tarfile.TarError as message:
            raise IOError(f"tar file error: {message}")

    # Delete local items that do not exist remotely.
    delete_items = set(local_items.keys()).difference(remote_items.keys())
    for name in delete_items:
        path = local_dir / name
        if not path.suffix:
            path = path.with_suffix(".md")
        path.unlink()

    if download_items or delete_items:
        print(
            f"{utils.iso_from_timestamp(tz=None)} Downloaded {len(download_items)} items. Deleted {len(delete_items)} items. {timer}"
        )


if __name__ == "__main__":
    sync(
        os.environ["CHAOS_REMOTE_URL"],
        os.environ["CHAOS_REMOTE_PASSWORD"],
        os.environ["CHAOS_LOCAL_DIR"],
    )
