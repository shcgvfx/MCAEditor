"""Install and open MCA Editor for Maya 2027 from Maya's Python tab.

Run this file once from Maya 2027's Script Editor. It downloads the latest
Windows Maya 2027 package listed by mcaeditor.com, installs mcaEditor.py into
the current Maya profile's plug-ins folder, enables autoload, and opens it.
"""

from __future__ import print_function

import io
import json
import os
import tempfile
import urllib.request
import zipfile

import maya.cmds as cmds


RELEASES_URL = "https://mcaeditor.com/releases.json"
USER_AGENT = "MCAEditor-Maya-Installer/1.0"
MAX_DOWNLOAD_BYTES = 100 * 1024 * 1024


def _download(url):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=30) as response:
        data = response.read(MAX_DOWNLOAD_BYTES + 1)
    if len(data) > MAX_DOWNLOAD_BYTES:
        raise RuntimeError("다운로드 파일이 100 MB 제한을 초과했습니다.")
    return data


def _maya_2027_install_paths():
    version = str(cmds.about(version=True))
    if not version.startswith("2027"):
        raise RuntimeError(
            "이 설치 스크립트는 Maya 2027 전용입니다. 현재 버전: {}".format(version)
        )

    prefs_dir = os.path.normpath(cmds.internalVar(userPrefDir=True))
    maya_version_dir = os.path.dirname(prefs_dir)
    if os.path.basename(maya_version_dir) != "2027":
        raise RuntimeError(
            "Maya 2027 사용자 설정 경로를 확인할 수 없습니다: {}".format(prefs_dir)
        )

    plugins_dir = os.path.join(maya_version_dir, "plug-ins")
    return plugins_dir, os.path.join(plugins_dir, "mcaEditor.py")


def _maya_2027_windows_download_url():
    manifest = json.loads(_download(RELEASES_URL).decode("utf-8"))
    releases = manifest.get("releases") or []
    if not releases:
        raise RuntimeError("공식 다운로드 목록에 릴리스가 없습니다.")

    downloads = releases[0].get("downloads", {}).get("maya", {})
    windows = downloads.get("windows", {})
    filename = windows.get("2027")
    if not filename:
        raise RuntimeError(
            "최신 공식 릴리스에 Maya 2027 Windows 빌드가 없습니다."
        )
    if os.path.basename(filename) != filename:
        raise RuntimeError("다운로드 파일명이 올바르지 않습니다: {}".format(filename))
    return "https://mcaeditor.com/downloads/maya/" + filename


def _install_plugin(plugin_path):
    archive_data = _download(_maya_2027_windows_download_url())
    try:
        archive = zipfile.ZipFile(io.BytesIO(archive_data), "r")
    except zipfile.BadZipFile:
        raise RuntimeError("공식 다운로드가 올바른 ZIP 파일이 아닙니다.")

    with archive:
        candidates = [
            item for item in archive.infolist()
            if item.filename.replace("\\", "/") == "mcaEditor.py"
        ]
        if len(candidates) != 1:
            raise RuntimeError("ZIP 안에서 mcaEditor.py를 하나 찾지 못했습니다.")
        plugin_data = archive.read(candidates[0])

    if not plugin_data.startswith(b'"""') and b"maya_useNewAPI" not in plugin_data[:4096]:
        raise RuntimeError("다운로드된 파일이 Maya 플러그인으로 확인되지 않았습니다.")

    plugins_dir = os.path.dirname(plugin_path)
    if not os.path.isdir(plugins_dir):
        os.makedirs(plugins_dir)

    temp_path = None
    try:
        handle, temp_path = tempfile.mkstemp(
            prefix="mcaEditor_", suffix=".py", dir=plugins_dir
        )
        with os.fdopen(handle, "wb") as output:
            output.write(plugin_data)
        if os.path.isfile(plugin_path):
            backup_path = plugin_path + ".bak"
            if os.path.exists(backup_path):
                os.remove(backup_path)
            os.replace(plugin_path, backup_path)
        os.replace(temp_path, plugin_path)
        temp_path = None
    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)


def install_and_open():
    plugins_dir, plugin_path = _maya_2027_install_paths()
    plugin_name = "mcaEditor.py"

    if not os.path.isfile(plugin_path):
        print("MCA Editor를 다운로드하고 설치합니다...")
        _install_plugin(plugin_path)
        print("설치 완료: {}".format(plugin_path))

    if not cmds.pluginInfo(plugin_name, query=True, registered=True):
        cmds.loadPlugin(plugin_path, quiet=True)
    elif not cmds.pluginInfo(plugin_name, query=True, loaded=True):
        cmds.loadPlugin(plugin_path, quiet=True)

    try:
        cmds.pluginInfo(plugin_name, edit=True, autoload=True)
    except Exception as exc:
        print("자동 로드 설정을 적용하지 못했습니다: {}".format(exc))

    from mca_maya.maya_window import show_mca_editor
    show_mca_editor()
    print("MCA Editor가 열렸습니다.")


try:
    install_and_open()
except Exception as exc:
    cmds.warning("MCA Editor 설치 실패: {}".format(exc))
    raise
