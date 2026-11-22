"""Configure and open MCA Editor in Maya 2027 from Maya's Python tab.

Run this script inside Maya 2027. It uses the MCA packages already installed
in the active profile's prefs directory and creates the missing plug-in entry
point in the matching Maya 2027 plug-ins directory.
"""

import os
import shutil
import sys
import tempfile

import maya.cmds as cmds


def _maya_2027_paths():
    version = str(cmds.about(version=True))
    if not version.startswith("2027"):
        raise RuntimeError(
            "This setup script requires Maya 2027. Current version: {}".format(version)
        )

    prefs_dir = os.path.normpath(cmds.internalVar(userPrefDir=True))
    maya_root = os.path.dirname(prefs_dir)
    if os.path.basename(maya_root) != "2027":
        raise RuntimeError("Could not identify the Maya 2027 profile: {}".format(prefs_dir))

    required_files = (
        os.path.join(prefs_dir, "mca_maya", "plugin_main.py"),
        os.path.join(prefs_dir, "mca_maya", "maya_window.py"),
    )
    missing = [path for path in required_files if not os.path.isfile(path)]
    if missing:
        raise RuntimeError(
            "MCA Editor packages are missing from the active Maya 2027 prefs directory:\n{}".format(
                "\n".join(missing)
            )
        )

    plugins_dir = os.path.join(maya_root, "plug-ins")
    return prefs_dir, plugins_dir, os.path.join(plugins_dir, "mcaEditor.py")


def _write_plugin_loader(plugins_dir, plugin_path):
    if not os.path.isdir(plugins_dir):
        os.makedirs(plugins_dir)

    loader = '''# -*- coding: utf-8 -*-
"""MCA Editor plug-in entry point for the active Maya 2027 profile."""
import os
import sys
import maya.cmds as cmds

_mca_packages = os.path.normpath(cmds.internalVar(userPrefDir=True))
if _mca_packages not in sys.path:
    sys.path.insert(0, _mca_packages)

import mca_maya.plugin_main as _mca_plugin

maya_useNewAPI = True
initializePlugin = _mca_plugin.initializePlugin
uninitializePlugin = _mca_plugin.uninitializePlugin
'''

    current = None
    if os.path.isfile(plugin_path):
        with open(plugin_path, "r", encoding="utf-8-sig") as source:
            current = source.read()
    if current == loader:
        return

    if current is not None:
        backup_path = plugin_path + ".bak"
        if not os.path.exists(backup_path):
            shutil.copy2(plugin_path, backup_path)

    temp_path = None
    try:
        handle, temp_path = tempfile.mkstemp(
            prefix="mcaEditor_", suffix=".py", dir=plugins_dir
        )
        with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as target:
            target.write(loader)
        os.replace(temp_path, plugin_path)
        temp_path = None
    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)


def install_and_open():
    prefs_dir, plugins_dir, plugin_path = _maya_2027_paths()
    _write_plugin_loader(plugins_dir, plugin_path)

    if prefs_dir not in sys.path:
        sys.path.insert(0, prefs_dir)

    try:
        loaded = cmds.pluginInfo(plugin_path, query=True, loaded=True)
    except RuntimeError:
        loaded = False
    if not loaded:
        cmds.loadPlugin(plugin_path, quiet=True)

    from mca_maya.maya_window import show_mca_editor
    show_mca_editor()
    print("MCA Editor is installed and open: {}".format(plugin_path))


try:
    install_and_open()
except Exception as exc:
    cmds.warning("MCA Editor setup failed: {}".format(exc))
    raise
