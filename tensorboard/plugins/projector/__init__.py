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
"""Public API for the Embedding Projector.

@@ProjectorPluginAsset
@@ProjectorConfig
@@EmbeddingInfo
@@EmbeddingMetadata
@@SpriteMetadata
@@write_sprite_image
"""


import io
import math
import os

import numpy as np

from google.protobuf import text_format as _text_format
from PIL import Image as _Image
from tensorboard.compat import tf
from tensorboard.plugins.projector import metadata as _metadata
from tensorboard.plugins.projector.projector_config_pb2 import (  # noqa: F401
    EmbeddingInfo,
)
from tensorboard.plugins.projector.projector_config_pb2 import (  # noqa: F401
    SpriteMetadata,
)
from tensorboard.plugins.projector.projector_config_pb2 import (  # noqa: F401
    ProjectorConfig,
)


def visualize_embeddings(logdir, config):
    """Stores a config file used by the embedding projector.

    Args:
      logdir: Directory into which to store the config file, as a `str`.
        For compatibility, can also be a `tf.compat.v1.summary.FileWriter`
        object open at the desired logdir.
      config: `tf.contrib.tensorboard.plugins.projector.ProjectorConfig`
        proto that holds the configuration for the projector such as paths to
        checkpoint files and metadata files for the embeddings. If
        `config.model_checkpoint_path` is none, it defaults to the
        `logdir` used by the summary_writer.

    Raises:
      ValueError: If the summary writer does not have a `logdir`.
    """
    # Convert from `tf.compat.v1.summary.FileWriter` if necessary.
    logdir = getattr(logdir, "get_logdir", lambda: logdir)()

    # Sanity checks.
    if logdir is None:
        raise ValueError("Expected logdir to be a path, but got None")

    # Saving the config file in the logdir.
    config_pbtxt = _text_format.MessageToString(config)
    path = os.path.join(logdir, _metadata.PROJECTOR_FILENAME)
    with tf.io.gfile.GFile(path, "w") as f:
        f.write(config_pbtxt)


def _to_pil_image(array):
    """Converts a uint8 `[height, width, channels]` array to a PIL image."""
    if array.shape[-1] == 1:
        array = array[..., 0]
    return _Image.fromarray(array)


# The projector refuses sprite images larger than this in either dimension.
_MAX_SPRITE_IMAGE_SIZE_PX = 8192


def write_sprite_image(images, path, thumbnail_size=None):
    """Writes a sprite image that the embedding projector can display.

    The images are laid out row by row, in order, on a square grid of
    `ceil(sqrt(N))` columns, which is the layout the projector expects.
    Unused cells at the end are left black (or transparent for RGBA).

    Example:

        dims = projector.write_sprite_image(images, "logs/sprite.png", (28, 28))
        embedding.sprite.image_path = "sprite.png"
        embedding.sprite.single_image_dim.extend(dims)

    Args:
      images: Array-like of `N` images, of shape `[N, height, width]` for
        grayscale or `[N, height, width, channels]` with 1, 3 or 4 channels.
        Integer values must be in `[0, 255]`; float values must be in
        `[0, 1]`.
      path: Path of the PNG file to write. Any path that `tf.io.gfile`
        supports can be used.
      thumbnail_size: Optional `(height, width)` to resize every image to.
        Defaults to the size of the input images.

    Returns:
      `[width, height]` of a single image in the sprite, for
      `SpriteMetadata.single_image_dim`.

    Raises:
      ValueError: If `images` has the wrong shape, holds no images, or the
        sprite would be larger than the projector can display.
    """
    images = np.asarray(images)
    if images.ndim == 3:
        images = images[..., np.newaxis]
    if images.ndim != 4 or images.shape[-1] not in (1, 3, 4):
        raise ValueError(
            "Expected images of shape [N, height, width] or "
            "[N, height, width, channels] with 1, 3 or 4 channels, but got "
            "shape %s" % (images.shape,)
        )
    if images.shape[0] < 1:
        raise ValueError("Expected at least one image")

    if np.issubdtype(images.dtype, np.floating):
        images = np.clip(images, 0.0, 1.0) * 255.0
    images = np.clip(np.rint(images), 0, 255).astype(np.uint8)

    if thumbnail_size is None:
        thumb_height, thumb_width = images.shape[1], images.shape[2]
    else:
        thumb_height, thumb_width = (int(d) for d in thumbnail_size)
        if thumb_height < 1 or thumb_width < 1:
            raise ValueError(
                "thumbnail_size must be positive, but got %r"
                % (thumbnail_size,)
            )

    num_images = images.shape[0]
    channels = images.shape[-1]
    per_row = int(math.ceil(math.sqrt(num_images)))
    sprite_height = per_row * thumb_height
    sprite_width = per_row * thumb_width
    if max(sprite_height, sprite_width) > _MAX_SPRITE_IMAGE_SIZE_PX:
        raise ValueError(
            "A sprite of %d images of %dx%d pixels would be %dx%d pixels, "
            "but the projector shows at most %dx%d pixels. Use a smaller "
            "thumbnail_size or fewer images."
            % (
                num_images,
                thumb_width,
                thumb_height,
                sprite_width,
                sprite_height,
                _MAX_SPRITE_IMAGE_SIZE_PX,
                _MAX_SPRITE_IMAGE_SIZE_PX,
            )
        )

    sprite = np.zeros((sprite_height, sprite_width, channels), np.uint8)
    for index, image in enumerate(images):
        if image.shape[:2] != (thumb_height, thumb_width):
            resized = _to_pil_image(image).resize(
                (thumb_width, thumb_height), _Image.BILINEAR
            )
            image = np.asarray(resized).reshape(
                thumb_height, thumb_width, channels
            )
        top = (index // per_row) * thumb_height
        left = (index % per_row) * thumb_width
        sprite[top : top + thumb_height, left : left + thumb_width] = image

    buffer = io.BytesIO()
    _to_pil_image(sprite).save(buffer, format="PNG")
    with tf.io.gfile.GFile(path, "wb") as f:
        f.write(buffer.getvalue())
    return [thumb_width, thumb_height]
