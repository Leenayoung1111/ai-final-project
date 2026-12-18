# -*- coding: utf-8 -*-
"""기록 CSV 를 읽어 분류별로 묶어 보는 프로그램.

실행
    python3 main.py

주의
    이 코드는 어딘가 고장나 있습니다. 어디가 왜 고장났는지 찾는 것이
    13주차의 첫 번째 일입니다. 고치기 전에 「명세」부터 복원하세요.
"""
import csv
import io
import tkinter as tk
from contextlib import redirect_stdout
from tkinter import ttk

import config


def 읽기(경로):
    """CSV 파일을 읽어 사전 목록으로 돌려줌."""
    행들 = []
    try:
        with open(경로, encoding="utf-8") as f:
            for 행 in csv.DictReader(f):
                행들.append(행)
    except (OSError, UnicodeDecodeError, csv.Error):
        return []
    return 행들


def 정제(행들, 설정):
    """쓸 수 없는 행을 걸러 내고 (날짜, 분류, 수치) 목록으로 바꾼다."""
    남김 = []
    버림 = {"수치가 비어 있음": 0, "숫자가 아님": 0, "범위 밖": 0}

    for 행 in 행들:
        분류 = 행[설정["분류열"]]
        원값 = 행[설정["수치열"]]

        if 원값 is None or 원값.strip() == "":
            버림["수치가 비어 있음"] += 1
            continue

        try:
            값 = int(원값)
        except ValueError:
            if "~" not in 원값:
                버림["숫자가 아님"] += 1
                continue

            try:
                시작, 끝 = 원값.split("~")
                시작시, 시작분 = map(int, 시작.split(":"))
                끝시, 끝분 = map(int, 끝.split(":"))

                시작분수 = 시작시 * 60 + 시작분
                끝분수 = 끝시 * 60 + 끝분
                수면분 = 끝분수 - 시작분수
                if 수면분 < 0:
                    수면분 += 24 * 60

                값 = 수면분 // 60
            except (ValueError, AttributeError):
                버림["숫자가 아님"] += 1
                continue

        if 값 < 0 or 값 > 설정["최댓값"]:
            버림["범위 밖"] += 1
            continue

        남김.append((행[설정["날짜열"]], 분류, 값))

    return 남김, 버림


def 묶기(남김):
    """분류별로 [합계, 건수, 최댓값] 을 한 번에 구한다."""
    합계 = {}
    건수 = {}
    최대 = {}

    for 날짜, 분류, 값 in 남김:
        if 분류 not in 합계:
            합계[분류] = 0
            건수[분류] = 0
            최대[분류] = 값

        합계[분류] = 합계[분류] + 값
        건수[분류] = 건수[분류] + 1
        if 값 > 최대[분류]:
            최대[분류] = 값

    return {"합계": 합계, "건수": 건수, "최댓값": 최대}


def 표_찍기(제목, 표, 단위):
    """분류별 숫자 하나를 큰 값부터 줄 세워 찍는다."""
    print()
    print("[%s]" % 제목)
    for 분류 in sorted(표, key=lambda k: -표[k]):
        if 단위 == "건":
            print("  %-12s %10s 건" % (분류, format(표[분류], ",")))
        else:
            print("  %-12s %10s %s" % (분류, format(표[분류], ","), 단위))


def 분석하고_출력하기(남김, 설정):
    """분류별 합계 · 건수 · 최댓값과 전체 평균을 화면에 찍는다."""
    단위 = 설정["단위"]
    결과 = 묶기(남김)
    합계 = 결과["합계"]
    건수 = 결과["건수"]
    최대 = 결과["최댓값"]

    표_찍기("분류별 합계", 합계, 단위)
    표_찍기("분류별 건수", 건수, "건")
    표_찍기("분류별 최댓값", 최대, 단위)

    print()
    if len(남김) > 0:
        전체합 = 0
        for 날짜, 분류, 값 in 남김:
            전체합 = 전체합 + 값
        print("전체 평균: %.1f %s" % (전체합 / len(남김), 단위))
    else:
        print("전체 평균: 분석할 행이 없습니다")


def 결과_창_띄우기(보고서, 합계):
    """분석 결과를 창에 표시하고 분류 검색을 제공한다."""
    창 = tk.Tk()
    창.title("%s 분석 결과" % config.설정()["이름"])
    창.geometry("720x600")

    본문 = ttk.Frame(창, padding=12)
    본문.pack(fill="both", expand=True)

    결과창 = tk.Text(본문, wrap="none", font=("Consolas", 11), height=25)
    결과창.insert("1.0", 보고서)
    결과창.configure(state="disabled")
    결과창.pack(fill="both", expand=True)

    검색줄 = ttk.Frame(본문, padding=(0, 10, 0, 0))
    검색줄.pack(fill="x")
    ttk.Label(검색줄, text="찾을 분류 이름:").pack(side="left")
    검색입력 = ttk.Entry(검색줄)
    검색입력.pack(side="left", fill="x", expand=True, padx=8)
    검색결과 = ttk.Label(본문, text="")
    검색결과.pack(anchor="w", pady=(6, 0))

    def 검색하기():
        검색어 = 검색입력.get().strip()
        if not 검색어:
            검색결과.configure(text="분류 이름을 입력하세요.")
        elif 검색어 in 합계:
            검색결과.configure(text="[검색 결과] %s: %s" % (검색어, 합계[검색어]))
        else:
            검색결과.configure(text="[검색 결과] '%s' 분류가 없습니다." % 검색어)

    ttk.Button(검색줄, text="검색", command=검색하기).pack(side="right")
    검색입력.bind("<Return>", lambda event: 검색하기())
    창.mainloop()


def main():
    import csv

    설정 = config.설정()
    보고서 = io.StringIO()
    with redirect_stdout(보고서):
        print("=== %s 분석 ===" % 설정["이름"])

        행들 = 읽기(설정["파일"])
        print("읽은 행 수: %d" % len(행들))

        남김, 버림 = 정제(행들, 설정)
        print("분석할 행 수: %d" % len(남김))
        print("버린 행 수: %d  (%s)" % (
            sum(버림.values()),
            " · ".join("%s %d" % (k, v) for k, v in 버림.items())))

        분석하고_출력하기(남김, 설정)

    합계 = {}
    for 행 in 남김:
        if isinstance(행, dict):
            구분 = 행.get("분류") or 행.get("구분") or "기타"
            값 = 행.get("값") if 행.get("값") is not None else 행.get("시간", 0)
        elif len(행) >= 3:
            _, 구분, 값 = 행[0], 행[1], 행[2]
        else:
            구분 = 행[0] if len(행) > 0 else "기타"
            값 = 행[1] if len(행) > 1 else 0
        try:
            합계[구분] = 합계.get(구분, 0) + float(값)
        except (TypeError, ValueError):
            pass

    with open("결과.csv", "w", encoding="utf-8-sig", newline="") as f:
        쓰기 = csv.writer(f)
        쓰기.writerow(["분류", "합계"])
        for 구분, 값 in sorted(합계.items(), key=lambda x: -x[1]):
            쓰기.writerow([구분, 값])

    print(보고서.getvalue())
    try:
        결과_창_띄우기(보고서.getvalue(), 합계)
    except tk.TclError as 오류:
        print("결과 창을 열 수 없습니다: %s" % 오류)
        검색어 = input("찾을 분류 이름(엔터 시 건너뜀): ").strip()
        if 검색어:
            if 검색어 in 합계:
                print("[검색 결과] %s: %s" % (검색어, 합계[검색어]))
            else:
                print("[검색 결과] '%s' 분류가 없습니다." % 검색어)


if __name__ == "__main__":
    main()