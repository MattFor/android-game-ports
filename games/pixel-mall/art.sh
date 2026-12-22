#!/usr/bin/env bash
# art.sh DECODED_DIR: make the 320x480 full-screen pictures 800 high (22:9 screens), from their own pixels
set -euo pipefail
tree=$(realpath "$1")
i=$tree/assets/sd/images
r=$tree/res/drawable-mdpi-v4
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
cd "$i"
# menu and loading: flat sky above, mirrored grass below (the pig on the loading picture is not repeated)
for f in ui_titlescreen_bg ui_loadingscreen_bg; do
    magick $f.png -crop 320x1+0+0 +repage -scale '320x160!' "$t/top.png"
    magick $f.png -crop 200x40+0+440 +repage \( +clone -flop \) +append -crop 320x40+0+0 +repage "$t/g.png"
    magick "$t/g.png" -flip "$t/f.png"
    magick "$t/top.png" $f.png "$t/f.png" "$t/g.png" "$t/f.png" "$t/g.png" -append -crop 320x800+0+0 +repage "$t/o.png"
    mv "$t/o.png" $f.png
done
# mall sky: 320 rows above; at night with the stars of the old picture, without its crane
magick BG_Morning.jpg -crop 320x1+0+0 +repage -scale '320x320!' BG_Morning.jpg -append -quality 95 "$t/m.jpg"
magick BG_Night.jpg -crop 320x320+0+0 +repage -flop -threshold 55% "$t/stars.png"
magick BG_Night.jpg -crop 320x1+0+2 +repage -scale '1x1!' -scale '320x320!' "$t/stars.png" -compose Lighten -composite BG_Night.jpg -append -quality 95 "$t/n.jpg"
mv "$t/m.jpg" BG_Morning.jpg
mv "$t/n.jpg" BG_Night.jpg
# hatched dim layer
magick pixel_graybg.png -write mpr:t +delete -size 320x800 tile:mpr:t "$t/o.png"
mv "$t/o.png" pixel_graybg.png
# splash: its lower shops again above, its upper shops again below
s=$r/splash_screen.png
magick \( "$s" -crop 320x160+0+320 +repage \) "$s" \( "$s" -crop 320x160+0+0 +repage \) -append "$t/o.png"
mv "$t/o.png" "$s"
