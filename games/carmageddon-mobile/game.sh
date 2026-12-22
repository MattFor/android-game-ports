# shellcheck shell=bash disable=SC2034
INPUT="APK of Carmageddon 1.8.507 (com.stainlessgames.carmageddon), with main.507.com.stainlessgames.carmageddon.obb beside it"
INPUT_SHA256=71c449d4a77b2226577908f3864e9d3c0fb14f01b88d155d04269e429c13251b
DATA=main.507.com.stainlessgames.carmageddon.obb
DATA_SHA256=f35bed98ef82c7c5b316437a3bb5cb89d2c0f917f06a9e07e4718024dc4a59e3
# The physics has a clock of its own: the picture may go as fast as the display.
SETTINGS="framerate=120"
JNI_LIBS="-lParsons -lGLESv1_CM"
