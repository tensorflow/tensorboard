load("//tensorboard/defs:defs.bzl", "tf_ng_web_test_suite", "tf_ts_library")

package(default_visibility = ["//tensorboard:internal"])

licenses(["notice"])

tf_ts_library(
    name = "tf_storage",
    srcs = [
        "index.ts",
        "storage.ts",
        "tf-storage-polymer.ts",
    ],
    strict_checks = False,
    deps = [
        ":tf_storage_lib",
        "//tensorboard/webapp:tb_polymer_interop_types",
        "@npm//@polymer/decorators",
        "@npm//@polymer/polymer",
        "@npm//@types/lodash",
        "@npm//lodash",
    ],
)

tf_ts_library(
    name = "tf_storage_lib",
    srcs = [
        "listeners.ts",
        "storage_utils.ts",
    ],
    strict_checks = False,
    deps = [
        "//tensorboard/components/tf_globals:tf_globals_lib",
    ],
)

tf_ts_library(
    name = "test_lib",
    testonly = True,
    srcs = [
        "storage-test.ts",
    ],
    deps = [
        ":tf_storage",
        "//tensorboard/components/tf_globals:tf_globals_lib",
        "@npm//@types/jasmine",
    ],
)

tf_ng_web_test_suite(
    name = "karma_test",
    deps = [
        ":test_lib",
    ],
)
