# Copyright 2016 The TensorFlow Authors. All Rights Reserved.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
# ==============================================================================
"""API tests for the projector plugin in TensorBoard."""


import io
import os

import numpy as np
import tensorflow as tf
from PIL import Image

from google.protobuf import text_format

from tensorboard.plugins import projector
from tensorboard.util import test_util


def create_dummy_config():
    return projector.ProjectorConfig(
        model_checkpoint_path="test",
        embeddings=[
            projector.EmbeddingInfo(
                tensor_name="tensor1",
                metadata_path="metadata1",
            ),
        ],
    )


class ProjectorApiTest(tf.test.TestCase):
    def test_visualize_embeddings_with_logdir(self):
        logdir = self.get_temp_dir()
        config = create_dummy_config()
        projector.visualize_embeddings(logdir, config)

        # Read the configurations from disk and make sure it matches the original.
        with tf.io.gfile.GFile(
            os.path.join(logdir, "projector_config.pbtxt")
        ) as f:
            config2 = projector.ProjectorConfig()
            text_format.Parse(f.read(), config2)

        self.assertEqual(config, config2)

    def test_visualize_embeddings_with_file_writer(self):
        if tf.__version__ == "stub":
            self.skipTest("Requires TensorFlow for FileWriter")
        logdir = self.get_temp_dir()
        config = create_dummy_config()

        with tf.compat.v1.Graph().as_default():
            with test_util.FileWriterCache.get(logdir) as writer:
                projector.visualize_embeddings(writer, config)

        # Read the configurations from disk and make sure it matches the original.
        with tf.io.gfile.GFile(
            os.path.join(logdir, "projector_config.pbtxt")
        ) as f:
            config2 = projector.ProjectorConfig()
            text_format.Parse(f.read(), config2)

        self.assertEqual(config, config2)

    def test_visualize_embeddings_no_logdir(self):
        with self.assertRaisesRegex(
            ValueError, "Expected logdir to be a path, but got None"
        ):
            projector.visualize_embeddings(None, create_dummy_config())


class WriteSpriteImageTest(tf.test.TestCase):
    def _read_png(self, path):
        with tf.io.gfile.GFile(path, "rb") as f:
            return np.asarray(Image.open(io.BytesIO(f.read())))

    def test_lays_out_images_row_by_row(self):
        # Five 2x3 RGB images, each filled with its own index.
        images = np.stack(
            [np.full((2, 3, 3), i, dtype=np.uint8) for i in range(5)]
        )
        path = os.path.join(self.get_temp_dir(), "sprite.png")
        dims = projector.write_sprite_image(images, path)

        self.assertEqual(dims, [3, 2])
        sprite = self._read_png(path)
        # ceil(sqrt(5)) = 3 images per row, so a 3x3 grid of 2x3 cells.
        self.assertEqual(sprite.shape, (6, 9, 3))
        for i in range(5):
            top, left = (i // 3) * 2, (i % 3) * 3
            np.testing.assert_array_equal(
                sprite[top : top + 2, left : left + 3], i
            )
        # The unused cells at the end stay black.
        np.testing.assert_array_equal(sprite[2:4, 6:9], 0)
        np.testing.assert_array_equal(sprite[4:6, 3:9], 0)

    def test_resizes_to_thumbnail_size(self):
        images = np.full((4, 10, 10, 3), 200, dtype=np.uint8)
        path = os.path.join(self.get_temp_dir(), "sprite.png")
        dims = projector.write_sprite_image(images, path, (4, 6))

        self.assertEqual(dims, [6, 4])
        sprite = self._read_png(path)
        self.assertEqual(sprite.shape, (8, 12, 3))
        np.testing.assert_array_equal(sprite, 200)

    def test_grayscale_and_float_images(self):
        images = np.full((2, 3, 3), 1.0, dtype=np.float32)
        path = os.path.join(self.get_temp_dir(), "sprite.png")
        projector.write_sprite_image(images, path)

        sprite = self._read_png(path)
        # ceil(sqrt(2)) = 2 images per row: one full row, one empty row.
        self.assertEqual(sprite.shape, (6, 6))
        np.testing.assert_array_equal(sprite[:3], 255)
        np.testing.assert_array_equal(sprite[3:], 0)

    def test_rejects_bad_shapes(self):
        path = os.path.join(self.get_temp_dir(), "sprite.png")
        with self.assertRaisesRegex(ValueError, "Expected images of shape"):
            projector.write_sprite_image(np.zeros((2, 3)), path)
        with self.assertRaisesRegex(ValueError, "Expected images of shape"):
            projector.write_sprite_image(np.zeros((2, 3, 3, 2)), path)
        with self.assertRaisesRegex(ValueError, "at least one image"):
            projector.write_sprite_image(np.zeros((0, 3, 3)), path)
        with self.assertRaisesRegex(ValueError, "must be positive"):
            projector.write_sprite_image(np.zeros((1, 3, 3)), path, (0, 3))

    def test_rejects_sprites_too_large_for_the_projector(self):
        images = np.zeros((5, 1, 1), dtype=np.uint8)
        path = os.path.join(self.get_temp_dir(), "sprite.png")
        with self.assertRaisesRegex(ValueError, "at most 8192x8192"):
            projector.write_sprite_image(images, path, (4097, 10))
        self.assertFalse(tf.io.gfile.exists(path))


if __name__ == "__main__":
    tf.test.main()
