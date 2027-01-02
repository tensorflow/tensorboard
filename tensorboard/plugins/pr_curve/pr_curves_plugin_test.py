# Copyright 2017 The TensorFlow Authors. All Rights Reserved.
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
"""Integration tests for the pr_curves plugin."""


import collections.abc
import functools
import os.path

import numpy as np
import tensorflow as tf
from werkzeug import test as werkzeug_test
from werkzeug import wrappers

from tensorboard import context
from tensorboard.backend.event_processing import (
    plugin_event_multiplexer as event_multiplexer,
)
from tensorboard.backend.event_processing import data_provider
from tensorboard.plugins import base_plugin
from tensorboard.plugins.pr_curve import pr_curve_demo
from tensorboard.plugins.pr_curve import pr_curves_plugin

# We use an absolute error instead of a relative one because the expected values
# are small. The default relative error (rtol) of 1e-7 yields many undesired
# test failures.
assert_allclose = functools.partial(
    np.testing.assert_allclose, rtol=0, atol=1e-7
)


class PrCurvesPluginTest(tf.test.TestCase):
    def setUp(self):
        super().setUp()
        logdir = os.path.join(self.get_temp_dir(), "logdir")

        # Generate data.
        pr_curve_demo.run_all(
            logdir=logdir, steps=3, thresholds=5, verbose=False
        )

        # Create a multiplexer for reading the data we just wrote.
        multiplexer = event_multiplexer.EventMultiplexer()
        multiplexer.AddRunsFromDirectory(logdir)
        multiplexer.Reload()
        provider = data_provider.MultiplexerDataProvider(multiplexer, logdir)

        context = base_plugin.TBContext(logdir=logdir, data_provider=provider)
        self.plugin = pr_curves_plugin.PrCurvesPlugin(context)

    def validatePrCurveEntry(
        self,
        expected_step,
        expected_precision,
        expected_recall,
        expected_true_positives,
        expected_false_positives,
        expected_true_negatives,
        expected_false_negatives,
        expected_thresholds,
        pr_curve_entry,
    ):
        """Checks that the values stored within a tensor are correct.

        Args:
          expected_step: The expected step.
          expected_precision: A list of float values.
          expected_recall: A list of float values.
          expected_true_positives: A list of int values.
          expected_false_positives: A list of int values.
          expected_true_negatives: A list of int values.
          expected_false_negatives: A list of int values.
          expected_thresholds: A list of floats ranging from 0 to 1.
          pr_curve_entry: The PR curve entry to evaluate.
        """
        self.assertEqual(expected_step, pr_curve_entry["step"])
        assert_allclose(expected_precision, pr_curve_entry["precision"])
        assert_allclose(expected_recall, pr_curve_entry["recall"])
        self.assertListEqual(
            expected_true_positives, pr_curve_entry["true_positives"]
        )
        self.assertListEqual(
            expected_false_positives, pr_curve_entry["false_positives"]
        )
        self.assertListEqual(
            expected_true_negatives, pr_curve_entry["true_negatives"]
        )
        self.assertListEqual(
            expected_false_negatives, pr_curve_entry["false_negatives"]
        )
        assert_allclose(expected_thresholds, pr_curve_entry["thresholds"])

    def computeCorrectDescription(self, standard_deviation):
        """Generates a correct description.

        Arguments:
          standard_deviation: An integer standard deviation value.

        Returns:
          The correct description given a standard deviation value.
        """
        description = (
            "<p>The probabilities used to create this PR curve are "
            "generated from a normal distribution. Its standard "
            "deviation is initially %d and decreases"
            " over time.</p>"
        ) % standard_deviation
        return description

    def testRoutesProvided(self):
        """Tests that the plugin offers the correct routes."""
        routes = self.plugin.get_plugin_apps()
        self.assertIsInstance(routes["/tags"], collections.abc.Callable)
        self.assertIsInstance(routes["/pr_curves"], collections.abc.Callable)

    def testTagsProvided(self):
        """Tests that tags are provided."""
        tags_response = self.plugin.tags_impl(context.RequestContext(), "123")

        # Assert that the runs are right.
        self.assertCountEqual(
            ["colors", "mask_every_other_prediction"],
            list(tags_response.keys()),
        )

        # Assert that the tags for each run are correct.
        self.assertCountEqual(
            ["red/pr_curves", "green/pr_curves", "blue/pr_curves"],
            list(tags_response["colors"].keys()),
        )
        self.assertCountEqual(
            ["red/pr_curves", "green/pr_curves", "blue/pr_curves"],
            list(tags_response["mask_every_other_prediction"].keys()),
        )

        # Verify the data for each run-tag combination.
        self.assertDictEqual(
            {
                "displayName": "classifying red",
                "description": self.computeCorrectDescription(168),
            },
            tags_response["colors"]["red/pr_curves"],
        )
        self.assertDictEqual(
            {
                "displayName": "classifying green",
                "description": self.computeCorrectDescription(210),
            },
            tags_response["colors"]["green/pr_curves"],
        )
        self.assertDictEqual(
            {
                "displayName": "classifying blue",
                "description": self.computeCorrectDescription(252),
            },
            tags_response["colors"]["blue/pr_curves"],
        )
        self.assertDictEqual(
            {
                "displayName": "classifying red",
                "description": self.computeCorrectDescription(168),
            },
            tags_response["mask_every_other_prediction"]["red/pr_curves"],
        )
        self.assertDictEqual(
            {
                "displayName": "classifying green",
                "description": self.computeCorrectDescription(210),
            },
            tags_response["mask_every_other_prediction"]["green/pr_curves"],
        )
        self.assertDictEqual(
            {
                "displayName": "classifying blue",
                "description": self.computeCorrectDescription(252),
            },
            tags_response["mask_every_other_prediction"]["blue/pr_curves"],
        )

    def testPrCurvesDataCorrect(self):
        """Tests that responses for PR curves for run-tag combos are
        correct."""
        pr_curves_response = self.plugin.pr_curves_impl(
            context.RequestContext(),
            "123",
            ["colors", "mask_every_other_prediction"],
            "blue/pr_curves",
        )

        # Assert that the runs are correct.
        self.assertCountEqual(
            ["colors", "mask_every_other_prediction"],
            list(pr_curves_response.keys()),
        )

        # Assert that PR curve data is correct for the colors run.
        entries = pr_curves_response["colors"]
        self.assertEqual(3, len(entries))
        self.validatePrCurveEntry(
            expected_step=0,
            expected_precision=[0.3333333, 0.3853211, 0.5421687, 0.75],
            expected_recall=[1.0, 0.84, 0.3, 0.04],
            expected_true_positives=[150, 126, 45, 6],
            expected_false_positives=[300, 201, 38, 2],
            expected_true_negatives=[0, 99, 262, 298],
            expected_false_negatives=[0, 24, 105, 144],
            expected_thresholds=[0.0, 0.25, 0.5, 0.75],
            pr_curve_entry=entries[0],
        )
        self.validatePrCurveEntry(
            expected_step=1,
            expected_precision=[0.3333333, 0.3855422, 0.5357143, 0.4],
            expected_recall=[1.0, 0.8533334, 0.3, 0.0266667],
            expected_true_positives=[150, 128, 45, 4],
            expected_false_positives=[300, 204, 39, 6],
            expected_true_negatives=[0, 96, 261, 294],
            expected_false_negatives=[0, 22, 105, 146],
            expected_thresholds=[0.0, 0.25, 0.5, 0.75],
            pr_curve_entry=entries[1],
        )
        self.validatePrCurveEntry(
            expected_step=2,
            expected_precision=[0.3333333, 0.3934426, 0.5064935, 0.6666667],
            expected_recall=[1.0, 0.8, 0.26, 0.0266667],
            expected_true_positives=[150, 120, 39, 4],
            expected_false_positives=[300, 185, 38, 2],
            expected_true_negatives=[0, 115, 262, 298],
            expected_false_negatives=[0, 30, 111, 146],
            expected_thresholds=[0.0, 0.25, 0.5, 0.75],
            pr_curve_entry=entries[2],
        )

        # Assert that PR curve data is correct for the mask_every_other_prediction
        # run.
        entries = pr_curves_response["mask_every_other_prediction"]
        self.assertEqual(3, len(entries))
        self.validatePrCurveEntry(
            expected_step=0,
            expected_precision=[0.3333333, 0.3786982, 0.5384616, 1.0],
            expected_recall=[1.0, 0.8533334, 0.28, 0.0666667],
            expected_true_positives=[75, 64, 21, 5],
            expected_false_positives=[150, 105, 18, 0],
            expected_true_negatives=[0, 45, 132, 150],
            expected_false_negatives=[0, 11, 54, 70],
            expected_thresholds=[0.0, 0.25, 0.5, 0.75],
            pr_curve_entry=entries[0],
        )
        self.validatePrCurveEntry(
            expected_step=1,
            expected_precision=[0.3333333, 0.3850932, 0.5, 0.25],
            expected_recall=[1.0, 0.8266667, 0.28, 0.0133333],
            expected_true_positives=[75, 62, 21, 1],
            expected_false_positives=[150, 99, 21, 3],
            expected_true_negatives=[0, 51, 129, 147],
            expected_false_negatives=[0, 13, 54, 74],
            expected_thresholds=[0.0, 0.25, 0.5, 0.75],
            pr_curve_entry=entries[1],
        )
        self.validatePrCurveEntry(
            expected_step=2,
            expected_precision=[0.3333333, 0.3986928, 0.4444444, 0.6666667],
            expected_recall=[1.0, 0.8133333, 0.2133333, 0.0266667],
            expected_true_positives=[75, 61, 16, 2],
            expected_false_positives=[150, 92, 20, 1],
            expected_true_negatives=[0, 58, 130, 149],
            expected_false_negatives=[0, 14, 59, 73],
            expected_thresholds=[0.0, 0.25, 0.5, 0.75],
            pr_curve_entry=entries[2],
        )

    def testPrCurvesRaisesValueErrorWhenNoData(self):
        """Tests that the method for obtaining PR curve data raises a
        ValueError.

        The handler should raise a ValueError when no PR curve data can
        be found for a certain run-tag combination.
        """
        with self.assertRaisesRegex(ValueError, r"No PR curves could be found"):
            self.plugin.pr_curves_impl(
                context.RequestContext(), "123", ["colors"], "non_existent_tag"
            )

        with self.assertRaisesRegex(ValueError, r"No PR curves could be found"):
            self.plugin.pr_curves_impl(
                context.RequestContext(),
                "123",
                ["non_existent_run"],
                "blue/pr_curves",
            )

    def testPrCurvesRouteMissingParamsReturns400(self):
        client = werkzeug_test.Client(
            self.plugin.pr_curves_route, wrappers.Response
        )
        response = client.get("/pr_curves")
        self.assertEqual(response.status_code, 400)
        self.assertIn("text/plain", response.headers["Content-Type"])
        self.assertIn(b"No runs provided", response.get_data())

        response = client.get("/pr_curves?run=colors")
        self.assertEqual(response.status_code, 400)
        self.assertIn("text/plain", response.headers["Content-Type"])
        self.assertIn(b"No tag provided", response.get_data())

    def testPluginIsNotActive(self):
        """Tests that the plugin is inactive when no relevant data exists."""
        empty_logdir = os.path.join(self.get_temp_dir(), "empty_logdir")
        multiplexer = event_multiplexer.EventMultiplexer()
        multiplexer.AddRunsFromDirectory(empty_logdir)
        multiplexer.Reload()
        context = base_plugin.TBContext(
            logdir=empty_logdir, multiplexer=multiplexer
        )
        plugin = pr_curves_plugin.PrCurvesPlugin(context)
        self.assertFalse(plugin.is_active())


if __name__ == "__main__":
    tf.test.main()
