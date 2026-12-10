#!/usr/bin/env bash
# Gera 1080p, Reel 9:16 e Quadrado 1:1 a partir de um master 4K (cores bt709 sem desvio laranja).
# Uso: bash formatos.sh master_4K.mp4 Prefixo_Saida   (ex.: GrowUp_Universe_Intro_v9)
set -e
IN="$1"; P="$2"
C="in_color_matrix=bt709:in_range=tv"; O="out_color_matrix=bt709:out_range=tv"
TAG="-colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a copy -movflags +faststart"
ffmpeg -v error -y -i "$IN" -vf "scale=1920:1080:flags=lanczos:$C:$O" -c:v libx264 -preset slow -crf 14 -pix_fmt yuv420p $TAG "${P}_1080p.mp4"
# Reel: fundo desfocado escuro + frente a 1760 px de largura (aprovado pelo Nuno)
ffmpeg -v error -y -threads 2 -i "$IN" -filter_complex "[0:v]scale=$C,format=gbrp,split[a][b];[a]scale=-2:1920,crop=1080:1920,gblur=sigma=60,eq=brightness=-0.22:saturation=0.8,vignette=PI/3[bg];[b]scale=1760:-2:flags=lanczos,crop=1080:ih[fg];[bg][fg]overlay=0:(H-h)/2-60,scale=$O,format=yuv420p" -c:v libx264 -preset slow -crf 16 $TAG "${P}_Reel_9x16.mp4"
ffmpeg -v error -y -threads 2 -i "$IN" -filter_complex "[0:v]scale=$C,format=gbrp,split[a][b];[a]scale=-2:1080,crop=1080:1080,gblur=sigma=30,eq=brightness=-0.08[bg];[b]scale=1440:-2:flags=lanczos,crop=1080:ih[fg];[bg][fg]overlay=0:(H-h)/2,scale=$O,format=yuv420p" -c:v libx264 -preset slow -crf 16 $TAG "${P}_Quadrado_1x1.mp4"
ls -l "${P}"_*.mp4
