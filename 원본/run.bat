@echo off
title 꼬순이 VTS 가동 중...
echo 가상환경 확인 및 실행 중...
:: 가상환경을 쓰고 있다면 아래 줄 주석(#) 해제하고 경로 맞추기
:: call venv/Scripts/activate
python vt.py
pause