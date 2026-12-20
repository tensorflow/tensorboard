# Copyright 2015 The TensorFlow Authors. All Rights Reserved.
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


import os
import shutil
from unittest import mock

import tensorflow as tf

from tensorboard.backend.event_processing import event_file_inspector as efi
from tensorboard.compat.proto import event_pb2
from tensorboard.compat.proto import summary_pb2
from tensorboard.util import test_util

tf.compat.v1.disable_v2_behavior()


class EventFileInspectorTest(tf.test.TestCase):
    def setUp(self):
        self.logdir = os.path.join(self.get_temp_dir(), "tfevents")
        self._MakeDirectoryIfNotExists(self.logdir)

    def tearDown(self):
        shutil.rmtree(self.logdir)

    def _MakeDirectoryIfNotExists(self, path):
        if not os.path.exists(path):
            os.mkdir(path)

    def _WriteScalarSummaries(self, data, subdirs=("",)):
        # Writes data to a tempfile in subdirs, and returns generator for the data.
        # If subdirs is given, writes data identically to all subdirectories.
        for subdir_ in subdirs:
            subdir = os.path.join(self.logdir, subdir_)
            self._MakeDirectoryIfNotExists(subdir)

            with test_util.FileWriterCache.get(subdir) as sw:
                for datum in data:
                    summary = summary_pb2.Summary()
                    if "simple_value" in datum:
                        summary.value.add(
                            tag=datum["tag"], simple_value=datum["simple_value"]
                        )
                        sw.add_summary(summary, global_step=datum["step"])
                    elif "histo" in datum:
                        summary.value.add(
                            tag=datum["tag"], histo=summary_pb2.HistogramProto()
                        )
                        sw.add_summary(summary, global_step=datum["step"])
                    elif "session_log" in datum:
                        sw.add_session_log(
                            datum["session_log"], global_step=datum["step"]
                        )

    def testEmptyLogdir(self):
        # Nothing was written to logdir
        units = efi.get_inspection_units(self.logdir)
        self.assertEqual([], units)

    def testGetAvailableTags(self):
        data = [
            {"tag": "c", "histo": 2, "step": 10},
            {"tag": "c", "histo": 2, "step": 11},
            {"tag": "c", "histo": 2, "step": 9},
            {"tag": "b", "simple_value": 2, "step": 20},
            {"tag": "b", "simple_value": 2, "step": 15},
            {"tag": "a", "simple_value": 2, "step": 3},
        ]
        self._WriteScalarSummaries(data)
        units = efi.get_inspection_units(self.logdir)
        tags = efi.get_unique_tags(units[0].field_to_obs)
        self.assertEqual(["a", "b"], tags["scalars"])
        self.assertEqual(["c"], tags["histograms"])

    def testInspectUsesFilenameOrder(self):
        files = ["events.out.tfevents.100", "events.out.tfevents.200"]
        for name, steps in zip(files, ((1, 2), (4, 3))):
            with tf.io.TFRecordWriter(os.path.join(self.logdir, name)) as writer:
                for step in steps:
                    event = event_pb2.Event(step=step)
                    event.summary.value.add(tag="loss", simple_value=1.0)
                    writer.write(event.SerializeToString())

        with mock.patch.object(tf.io.gfile, "listdir", return_value=files[::-1]):
            unit = efi.get_inspection_units(logdir=self.logdir)[0]
            events = efi.generators_from_logdir(self.logdir)[0]

        stats = efi.get_dict_to_print(unit.field_to_obs)["scalars"]
        self.assertEqual(stats["first_step"], 1)
        self.assertEqual(stats["last_step"], 3)
        self.assertEqual(stats["outoforder_steps"], [(4, 3)])
        self.assertEqual([event.step for event in events], [1, 2, 4, 3])

    def testInspectAll(self):
        data = [
            {"tag": "c", "histo": 2, "step": 10},
            {"tag": "c", "histo": 2, "step": 11},
            {"tag": "c", "histo": 2, "step": 9},
            {"tag": "b", "simple_value": 2, "step": 20},
            {"tag": "b", "simple_value": 2, "step": 15},
            {"tag": "a", "simple_value": 2, "step": 3},
        ]
        self._WriteScalarSummaries(data)
        units = efi.get_inspection_units(self.logdir)
        printable = efi.get_dict_to_print(units[0].field_to_obs)
        self.assertEqual(printable["histograms"]["max_step"], 11)
        self.assertEqual(printable["histograms"]["min_step"], 9)
        self.assertEqual(printable["histograms"]["num_steps"], 3)
        self.assertEqual(printable["histograms"]["last_step"], 9)
        self.assertEqual(printable["histograms"]["first_step"], 10)
        self.assertEqual(printable["histograms"]["outoforder_steps"], [(11, 9)])

        self.assertEqual(printable["scalars"]["max_step"], 20)
        self.assertEqual(printable["scalars"]["min_step"], 3)
        self.assertEqual(printable["scalars"]["num_steps"], 3)
        self.assertEqual(printable["scalars"]["last_step"], 3)
        self.assertEqual(printable["scalars"]["first_step"], 20)
        self.assertEqual(
            printable["scalars"]["outoforder_steps"], [(20, 15), (15, 3)]
        )

    def testInspectTag(self):
        data = [
            {"tag": "c", "histo": 2, "step": 10},
            {"tag": "c", "histo": 2, "step": 11},
            {"tag": "c", "histo": 2, "step": 9},
            {"tag": "b", "histo": 2, "step": 20},
            {"tag": "b", "simple_value": 2, "step": 15},
            {"tag": "a", "simple_value": 2, "step": 3},
        ]
        self._WriteScalarSummaries(data)
        units = efi.get_inspection_units(self.logdir, tag="c")
        printable = efi.get_dict_to_print(units[0].field_to_obs)
        self.assertEqual(printable["histograms"]["max_step"], 11)
        self.assertEqual(printable["histograms"]["min_step"], 9)
        self.assertEqual(printable["histograms"]["num_steps"], 3)
        self.assertEqual(printable["histograms"]["last_step"], 9)
        self.assertEqual(printable["histograms"]["first_step"], 10)
        self.assertEqual(printable["histograms"]["outoforder_steps"], [(11, 9)])
        self.assertEqual(printable["scalars"], None)

    def testSessionLogSummaries(self):
        data = [
            {
                "session_log": event_pb2.SessionLog(
                    status=event_pb2.SessionLog.START
                ),
                "step": 0,
            },
            {
                "session_log": event_pb2.SessionLog(
                    status=event_pb2.SessionLog.CHECKPOINT
                ),
                "step": 1,
            },
            {
                "session_log": event_pb2.SessionLog(
                    status=event_pb2.SessionLog.CHECKPOINT
                ),
                "step": 2,
            },
            {
                "session_log": event_pb2.SessionLog(
                    status=event_pb2.SessionLog.CHECKPOINT
                ),
                "step": 3,
            },
            {
                "session_log": event_pb2.SessionLog(
                    status=event_pb2.SessionLog.STOP
                ),
                "step": 4,
            },
            {
                "session_log": event_pb2.SessionLog(
                    status=event_pb2.SessionLog.START
                ),
                "step": 5,
            },
            {
                "session_log": event_pb2.SessionLog(
                    status=event_pb2.SessionLog.STOP
                ),
                "step": 6,
            },
        ]

        self._WriteScalarSummaries(data)
        units = efi.get_inspection_units(self.logdir)
        self.assertEqual(1, len(units))
        printable = efi.get_dict_to_print(units[0].field_to_obs)
        self.assertEqual(printable["sessionlog:start"]["steps"], [0, 5])
        self.assertEqual(printable["sessionlog:stop"]["steps"], [4, 6])
        self.assertEqual(printable["sessionlog:checkpoint"]["num_steps"], 3)

    def testInspectAllWithNestedLogdirs(self):
        data = [
            {"tag": "c", "simple_value": 2, "step": 10},
            {"tag": "c", "simple_value": 2, "step": 11},
            {"tag": "c", "simple_value": 2, "step": 9},
            {"tag": "b", "simple_value": 2, "step": 20},
            {"tag": "b", "simple_value": 2, "step": 15},
            {"tag": "a", "simple_value": 2, "step": 3},
        ]

        subdirs = ["eval", "train"]
        self._WriteScalarSummaries(data, subdirs=subdirs)
        units = efi.get_inspection_units(self.logdir)
        self.assertEqual(2, len(units))
        directory_names = [os.path.join(self.logdir, name) for name in subdirs]
        self.assertEqual(directory_names, sorted([unit.name for unit in units]))

        for unit in units:
            printable = efi.get_dict_to_print(unit.field_to_obs)["scalars"]
            self.assertEqual(printable["max_step"], 20)
            self.assertEqual(printable["min_step"], 3)
            self.assertEqual(printable["num_steps"], 6)
            self.assertEqual(printable["last_step"], 3)
            self.assertEqual(printable["first_step"], 10)
            self.assertEqual(
                printable["outoforder_steps"], [(11, 9), (20, 15), (15, 3)]
            )


if __name__ == "__main__":
    tf.test.main()
