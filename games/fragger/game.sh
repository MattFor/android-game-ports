# shellcheck shell=bash disable=SC2034
INPUT="APK of Fragger 1.1.3, the edition with world 1 (com.miniclip.fraggerfree)"
INPUT_SHA256=9cb4d99a647bace66cfec458feabc432cce35587294c676ff3fb9d62d61b8738
# The game shows its frames from Java, where the translator cannot pace them.
SETTINGS="framerate=0"
JNI_LIBS=-lfragger
