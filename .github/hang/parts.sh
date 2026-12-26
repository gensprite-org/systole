# How long pictures take with one part of the camera's look after the other.
S=$PWD/bin/systole; one() { s=$(date +%s%N); out=$(timeout -k 5 $1 "$S" shot "$PWD/x-$2.png" 2>&1); got=$?; echo "$(( ($(date +%s%N) - s) / 1000000 )) ms, exit $got: $2 $(echo "$out" | cut -c1-200)"; }
"$S" start tests/looks | cut -c1-80
one 60 plain
"$S" patch ball '{"tones":{"curve":"camera"}}' | cut -c1-80; one 150 camera
"$S" patch ball '{"haze":{}}' | cut -c1-80; one 150 camera+haze
"$S" patch ball '{"haze":null,"sky":{"real":true,"clouds":0}}' | cut -c1-80; one 200 camera+air
"$S" patch camera '{"effects":[{"kind":"steady"}]}' | cut -c1-80; one 200 camera+air+steady
"$S" patch camera '{"effects":null}' | cut -c1-80; "$S" patch ball '{"sky":{"real":true,"clouds":0.3}}' | cut -c1-80; one ${1:-600} camera+clouds
"$S" stop | cut -c1-80
