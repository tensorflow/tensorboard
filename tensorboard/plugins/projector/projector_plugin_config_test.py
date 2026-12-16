# -*- coding: utf-8 -*-
# Copyright 2026 The TensorFlow Authors. All Rights Reserved.
#
# Licensed under the Apache License, Version 2.0 which accompanies this
# distribution, and is available at
#     http://www.apache.org/licenses/LICENSE-2.0
# ==============================================================================
"""Tests for confinement of projector config paths."""

import os
import tempfile
import unittest

from google.protobuf import text_format

from tensorboard.plugins import base_plugin
from tensorboard.plugins.projector import projector_config_pb2
from tensorboard.plugins.projector import projector_plugin


class ProjectorConfigPathConfinementTest(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp_dir.cleanup)
        self.logdir = os.path.join(self.tmp_dir.name, "logdir")
        self.outside_dir = os.path.join(self.tmp_dir.name, "outside")
        os.makedirs(self.logdir)
        os.makedirs(self.outside_dir)

    def _write_config(self, checkpoint_path):
        config = projector_config_pb2.ProjectorConfig()
        config.model_checkpoint_path = checkpoint_path
        path = os.path.join(self.logdir, "projector_config.pbtxt")
        with open(path, "w") as f:
            f.write(text_format.MessageToString(config))

    def _read_configs(self):
        context = base_plugin.TBContext(logdir=self.logdir, data_provider=None)
        plugin = projector_plugin.ProjectorPlugin(context)
        return plugin._read_latest_config_files([(".", self.logdir)])[0]

    def test_model_checkpoint_path_outside_config_dir_is_rejected(self):
        outside_checkpoint = os.path.join(
            self.outside_dir, "victim_model.ckpt"
        )
        self._write_config(outside_checkpoint)

        configs = self._read_configs()

        self.assertNotIn(
            ".",
            configs,
            "checkpoint outside the config directory must not be served",
        )

    def test_model_checkpoint_path_traversal_outside_config_dir_is_rejected(self):
        self._write_config("../outside/victim_model.ckpt")

        configs = self._read_configs()

        self.assertNotIn(".", configs)

    def test_relative_model_checkpoint_path_inside_config_dir_is_allowed(self):
        self._write_config("inside_model.ckpt")

        configs = self._read_configs()

        self.assertIn(".", configs)
        self.assertEqual(
            configs["."].model_checkpoint_path,
            os.path.realpath(os.path.join(self.logdir, "inside_model.ckpt")),
        )


if __name__ == "__main__":
    unittest.main()
