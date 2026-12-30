# Copyright 2026 The TensorFlow Authors. All Rights Reserved.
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
"""Tests for the pywrap_tensorflow stub."""


from tensorboard import test as tb_test
from tensorboard.compat.tensorflow_stub import pywrap_tensorflow


class PywrapTensorflowStubTest(tb_test.TestCase):
    def testUnknownAttributeRaisesAttributeError(self):
        with self.assertRaises(AttributeError):
            pywrap_tensorflow.NotARealBinding
        self.assertFalse(hasattr(pywrap_tensorflow, "NotARealBinding"))
        self.assertIsNone(getattr(pywrap_tensorflow, "NotARealBinding", None))

    def testDefinedNamesStillAvailable(self):
        self.assertTrue(callable(pywrap_tensorflow.PyRecordReader_New))
        self.assertEqual(pywrap_tensorflow.TF_bfloat16_type(), 0)
        self.assertEqual(pywrap_tensorflow.TFE_DEVICE_PLACEMENT_SILENT, 0)
        # Known CRC-32C value for b"123456789" is 0xE3069283.
        self.assertEqual(pywrap_tensorflow.crc32c(b"123456789"), 0xE3069283)


if __name__ == "__main__":
    tb_test.main()
