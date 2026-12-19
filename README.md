# <img src="./src/icons/librer.png" width=30> LIBRER

A cross-platform GUI file cataloging program with extensive customization options to suit user preferences. Highly optimized for multi-core parallel search speed, data integrity, and repository portability.

⚠️ IMPORTANT NOTE FOR v.2

Legacy record format is supported only as a source for import operations.

Old records must be imported manually, once.

💡 Consider setting the compression level to Maximum before importing.

## Features

- Scan a selected directory tree and save it as an independent `.librer` record.
- Optionally collect **custom data** by running configured commands or scripts on matching files.
- Import and export records, and import catalogs from **Cathy** (`.caf`), **VVV** (CSV), and **Where Is It?** (XML).
- Search file names and custom data with regular expressions, glob patterns, or fuzzy matching.

## Screenshots

#### Main window, new record creation dialog, and **custom data** extraction in progress
![](info/scanning.png)

#### Search dialog
![](info/search.png)

#### Context menu
![](info/menu.png)

## [Download](https://github.com/PJDude/librer/releases)
Portable executable packages for **Linux** and **Windows**, built with [PyInstaller](https://pyinstaller.org/en/stable), are available on the [Releases](https://github.com/PJDude/librer/releases) page. Builds made with the [Nuitka](https://github.com/Nuitka/Nuitka) compiler are also available.

## [Review on MajorGeeks](https://www.majorgeeks.com/files/details/librer.html)

## [Review on Softpedia](https://www.softpedia.com/get/Others/File-CD-DVD-Catalog/Librer.shtml)


## News in version 2.x
- The record file format rewritten from scratch, replacing most uses of pickle with MessagePack. This avoids pickle's code-execution behavior when loading serialized data.

    Backward compatibility with the legacy data format is maintained. Importing legacy records is recommended.
- An initial Flatpak installer for Linux was added, with some limitations.

## Migrating records from an older installation

For this prerelease, the suggested migration method is to import all existing records into the new installation:

1. Make a backup of the old installation's `data` directory, which contains its `.dat` records.
2. Start the new Librer version and choose **File → Import record…**.
3. In the file picker, open the old `data` directory and select all the `.dat` record files. The picker supports selecting multiple files at once.
4. Let the import finish, then check that the expected records appear in the new installation.

## Guidelines for crafting Custom Data Extractors
Custom data extractor (CDE) is a command invoked with the full path to a file as an argument. It should write the desired text to standard output (`stdout`). A CDE can be an executable (e.g., 7-Zip, zip, FFmpeg, or md5sum) or a shell script (e.g., `extract.sh` or `extract.bat`). It should run in a reasonable amount of time and produce a manageable amount of output. CDE rules can select files by glob pattern and file-size range.

### [Custom Data Extractor Tutorial](./info/tutorial.md)

### Examples of software suitable for creating Custom Data Extractors:

[7-Zip](https://www.7-zip.org/) - lists the contents of many popular archive formats.

[ExifTool](https://exiftool.sourceforge.net/) - extracts metadata from images, executables, and many other file types.

[FFprobe](https://ffmpeg.org/ffprobe.html) and [MediaInfo](https://mediaarea.net/en/MediaInfo) - extract tags and other metadata from multimedia files such as MP3, MP4, and MKV.

Basic shell commands such as [type](https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/type), [more](https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/more), and [cat](https://linuxize.com/post/linux-cat-command/).

## Usage tips
- Avoid destructive actions in custom data extractor scripts.
- Keep collected custom data concise to speed up scanning and searching and to reduce record size.
- If a general-purpose tool produces unnecessary output, use a wrapper script (`.sh` or `.bat`) to filter it.
- Custom data is optional; Librer can catalog the file system without it.

## Supported platforms
- Linux
- Windows 10 and 11

## Portability
**Librer** writes log files, configuration, and records at runtime. By default, these are stored in the `logs` and `data` subfolders beside the application. Flatpak builds use the user's XDG data directory.

## [Importing data from "Where Is It?"](./info/wii_import.md)

## Importing data from "Cathy"
Simply use the action from the File menu.

## Importing data from "VVV" (Virtual Volumes View)
Simply use the action from the File menu. Make sure the CSV data file is exported from VVV using the pipe (|) separator and without including headers.

## Technical information

A Librer record represents one scan or imported catalog and appears as a top-level item in the main tree. It contains a directory tree and any collected custom data, and is stored as a single `.librer` file in the Librer data directory. Record sections use [MessagePack](https://github.com/msgpack/msgpack-python) serialization and [Zstandard](https://pypi.org/project/zstandard/) compression. Records are independent of each other and are not modified after creation; they can be deleted or exported. Fuzzy matching uses `SequenceMatcher` from Python's [difflib](https://docs.python.org/3/library/difflib.html) module. Searches run in subprocesses, and the maximum number of simultaneous subprocesses is configurable, up to the number of available CPU cores.

###### Manual build (Linux):
```
pip install -r requirements.txt
./scripts/icons.convert.sh
./scripts/version.gen.sh
./scripts/pyinstaller.run.sh
```
###### Manual build (windows):
```
pip install -r requirements.txt
.\scripts\icons.convert.bat
.\scripts\version.gen.bat
.\scripts\pyinstaller.run.bat
```
###### Run from source (Linux):
From the repository root, install the dependencies and generate the icon and
version files, then launch Librer on a graphical desktop:

```sh
python3 -m pip install -r requirements.txt
./scripts/icons.convert.sh
./scripts/version.gen.sh

python3 ./src/librer.py
```

## Ideas for future development
- Gather **custom data** not only as text but also as binary files and store it in the record (e.g., image thumbnails).
- Calculate file **CRCs** to find duplicates across records and verify files against a saved catalog.
- Compare records, for example, two scans of the same file system made at different times.

## Licensing
- **Librer** is licensed under the **[MIT License](./LICENSE)**.

## Check out my [homepage](https://github.com/PJDude) for other projects.
