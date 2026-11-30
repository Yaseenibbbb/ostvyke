#!/bin/bash
# concat the 4 video chunks, add the narration (loudness-normalised speech), export + QA
set -e
cd "$(dirname "$0")"
OUT=../Gesundheitswaechter_Prototyp_Demovideo_P3.mp4
printf "file 'out/chunk_0.mp4'\nfile 'out/chunk_1.mp4'\nfile 'out/chunk_2.mp4'\nfile 'out/chunk_3.mp4'\n" > out/list.txt
ffmpeg -y -loglevel error -f concat -safe 0 -i out/list.txt -c copy out/video.mp4
ffmpeg -y -loglevel error -i narration.wav -af "highpass=f=70,loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000" -ar 48000 out/narration_norm.wav
ffmpeg -y -loglevel error -i out/video.mp4 -i out/narration_norm.wav -map 0:v -map 1:a \
  -c:v libx264 -preset slow -crf 16 -profile:v high -pix_fmt yuv420p -r 30 \
  -color_primaries bt709 -color_trc bt709 -colorspace bt709 \
  -c:a aac -b:a 192k -ar 48000 -movflags +faststart -shortest "$OUT"
cp Gesundheitswaechter_Demo_Untertitel.srt ../
echo "== probe"; ffprobe -v error -show_entries format=duration,size:stream=codec_name,width,height,r_frame_rate,pix_fmt,nb_frames -of compact "$OUT"
echo "== full decode test"; ffmpeg -v error -i "$OUT" -f null - && echo "decodes cleanly end to end"
echo "== loudness"; ffmpeg -i "$OUT" -af ebur128=peak=true -f null - 2>&1 | grep -E "I:|Peak:" | tail -2
ffmpeg -y -loglevel error -i "$OUT" -vf "fps=1/6,scale=384:-1,tile=8x6" -frames:v 1 out/contact.png
