"""Korean UI translations for ESYS_OpenLauncher_Free.

The application is Korean-first. E-Sys/CAFD identifiers, file paths, command output,
hex values and user data are deliberately left unchanged.
"""
import re
import tkinter as tk
from tkinter import messagebox

LANGUAGE = "ko"
SUPPORTED_LANGUAGES = {"ko": "한국어", "en": "English", "ja": "日本語", "zh": "简体中文", "es": "Español", "fr": "Français", "ru": "Русский", "de": "Deutsch"}
_LOCALE_TRANSLATIONS = {
    "en": {},
    "ja": {"Home":"ホーム","Settings":"設定","Activity":"履歴","Language":"言語","UI language":"表示言語","Appearance":"外観","Color theme":"カラーテーマ","Save settings":"設定を保存","Paths":"パス","Options":"オプション"},
    "zh": {"Home":"主页","Settings":"设置","Activity":"活动记录","Language":"语言","UI language":"界面语言","Appearance":"外观","Color theme":"颜色主题","Save settings":"保存设置","Paths":"路径","Options":"选项"},
    "es": {"Home":"Inicio","Settings":"Configuración","Activity":"Actividad","Language":"Idioma","UI language":"Idioma de la interfaz","Appearance":"Apariencia","Color theme":"Tema de color","Save settings":"Guardar configuración","Paths":"Rutas","Options":"Opciones"},
    "fr": {"Home":"Accueil","Settings":"Paramètres","Activity":"Activité","Language":"Langue","UI language":"Langue de l’interface","Appearance":"Apparence","Color theme":"Thème de couleur","Save settings":"Enregistrer les paramètres","Paths":"Chemins","Options":"Options"},
    "ru": {"Home":"Главная","Settings":"Настройки","Activity":"Журнал","Language":"Язык","UI language":"Язык интерфейса","Appearance":"Внешний вид","Color theme":"Цветовая тема","Save settings":"Сохранить настройки","Paths":"Пути","Options":"Параметры"},
    "de": {"Home":"Startseite","Settings":"Einstellungen","Activity":"Aktivität","Language":"Sprache","UI language":"Oberflächensprache","Appearance":"Darstellung","Color theme":"Farbschema","Save settings":"Einstellungen speichern","Paths":"Pfade","Options":"Optionen"},
}
def set_language(language):
    global LANGUAGE
    LANGUAGE = language if language in SUPPORTED_LANGUAGES else "ko"


_TRANSLATIONS = {
    "Home": "홈",
    "Settings": "설정",
    "Activity": "작업 기록",
    "Start E-Sys, build definitions, stay up to date": "E-Sys 실행, 정의 파일 생성 및 업데이트",
    "Paths and options, saved to config.json": "경로 및 옵션 설정 (config.json에 저장)",
    "Everything ESYS_OpenLauncher_Free did this session": "이번 실행 중 런처가 수행한 모든 작업",
    "E-Sys folder": "E-Sys 폴더",
    "psdzdata folder": "psdzdata 폴더",
    "Main series": "차량 메인 시리즈",
    "Reference vehicle": "참조 차량",
    "E-Sys UI scale": "E-Sys 화면 배율",
    "E-Sys language": "E-Sys 언어",
    "Workspace": "작업 폴더",
    "BimmerCode backups": "BimmerCode 백업",
    "Cheat sheets": "치트시트",
    "ISTA DiagDocDb": "ISTA DiagDocDb",
    "contains E-Sys.bat, jre\\ and lib\\": "E-Sys.bat, jre\\ 및 lib\\ 폴더가 있는 위치",
    "empty = the one E-Sys is set up with": "비워두면 E-Sys에 설정된 경로를 사용합니다",
    "Your car's main series (F030 for an F82). Value labels and their option codes are worked out for it; names don't depend on it. Not the E-Sys target: see the lookup below": "차량의 메인 시리즈입니다. 값 설명과 옵션 코드를 이 시리즈 기준으로 계산합니다. E-Sys 연결 대상과는 다릅니다.",
    "shortens value labels to what matters for this vehicle class": "이 차량 등급에 필요한 값 설명만 간결하게 표시합니다",
    "try 1 if E-Sys's window gets drawn over itself on a scaled display": "배율이 적용된 화면에서 E-Sys 창이 겹치면 1을 시도하세요",
    "E-Sys's menus and messages, for E-Sys started by ESYS_OpenLauncher_Free": "런처에서 실행한 E-Sys의 메뉴 및 메시지 언어",
    "DB, decrypted cache, definitions, logs (never committed)": "DB, 복호화 캐시, 정의 파일 및 로그 저장 위치 (GitHub에 업로드되지 않음)",
    "optional: folder with your .cod (iOS) or .dat (Android) backups": "선택 사항: .cod(iOS) 또는 .dat(Android) 백업 폴더",
    "optional: FDL cheat-sheet XMLs (imported locally only)": "선택 사항: FDL 치트시트 XML 폴더 (로컬에서만 가져옴)",
    "optional: decrypted DiagDocDb .sqlite (option-code titles)": "선택 사항: 복호화된 DiagDocDb .sqlite 파일 (옵션 코드 설명)",
    "Launch": "실행",
    "Launch E-Sys or BimmerCode Backup Editor": "E-Sys 또는 BimmerCode 백업 편집기를 실행합니다",
    "▶  Start E-Sys": "▶  E-Sys 실행",
    "BimmerCode Backup Editor": "BimmerCode 백업 편집기",
    "E-SYS": "E-Sys",
    "PSDZDATA": "PSDZDATA",
    "E-SYS LABELS": "E-Sys 설명",
    "BACKUP EDITOR": "백업 편집기",
    "Definitions": "정의 파일",
    "Build definitions": "정의 파일 생성",
    "Apply names": "이름 적용",
    "Check contributions": "기여 파일 검사",
    "Updates": "업데이트",
    "Check for updates": "업데이트 확인",
    "Update now": "지금 업데이트",
    "... up to date": "최신 상태입니다",
    "DEFINITIONS (NAMES)": "정의 파일 (이름)",
    "LAUNCHER": "런처",
    "Check for launcher update": "런처 업데이트 확인",
    "Force update": "강제 업데이트",
    "Back to stable": "정식 버전으로 복귀",
    "You're on the v0 preview": "현재 v0 미리보기 버전입니다",
    "Try the preview": "미리보기 버전 사용",
    "Test the next v0 version early; Back to stable returns any time": "다음 v0 버전을 먼저 사용합니다. 언제든 정식 버전으로 돌아갈 수 있습니다.",
    "Names": "이름 파일",
    "Logs": "로그",
    "Desktop shortcut": "바탕 화면 바로가기",
    "Ready.": "준비 완료.",
    "Launch options": "실행 옵션",
    "Clean boot (troubleshooting)": "클린 실행 (문제 해결)",
    "Turn all features on": "모든 기능 켜기",
    "All features on": "모든 기능 켜짐",
    "Paths": "경로",
    "Browse": "찾아보기",
    "Options": "옵션",
    "Save settings": "설정 저장",
    "Open logs folder": "로그 폴더 열기",
    "Clear": "지우기",
    "All": "전체",
    "SQLite": "SQLite",
    "Chassis lookup: main series and E-Sys connection target": "차종 코드 조회: 메인 시리즈 및 E-Sys 연결 대상",
    "Choose your chassis code": "차종 코드 선택",
    "No chassis list yet: Check for updates brings data\\fa": "차종 목록이 없습니다. 업데이트 확인을 눌러 데이터를 가져오세요.",
    "Export every CAFD version (bigger; otherwise the newest 3 plus the versions in your BimmerCode backups)": "모든 CAFD 버전 내보내기 (파일이 커집니다. 해제 시 최신 3개 및 BimmerCode 백업 버전만 포함)",
    "Try anyway: allow Cheat Sheet Apply on E-Sys versions ESYS_OpenLauncher_Free wasn't tested with (tested: 3.x, 22.x, 24.x, 25.x, 26.x)": "시험되지 않은 E-Sys 버전에서도 치트시트 적용 허용 (테스트 버전: 3.x, 22.x, 24.x, 25.x, 26.x)",
    "Settings saved to config.json": "설정을 config.json에 저장했습니다",
    "Found": "찾음",
    "Not found": "찾을 수 없음",
    "Set the E-Sys folder in Settings": "설정에서 E-Sys 폴더를 지정하세요",
    "Ready": "준비",
    "Check the psdzdata folder": "psdzdata 폴더를 확인하세요",
    "Others built on demand": "그 외 항목은 필요할 때 생성",
    "On demand": "필요 시 생성",
    "Built as you open CAFDs": "CAFD를 열 때 생성",
    "Definitions built": "정의 파일 생성 완료",
    "Built when you open it": "열 때 생성",
    "Working...": "작업 중...",
    "Update definitions": "정의 파일 업데이트",
    "Launcher up to date": "런처가 최신 상태입니다",
    "Launcher updates off": "런처 업데이트가 꺼져 있습니다",
    "Update launcher": "런처 업데이트",
    "Launcher update available on GitHub": "GitHub에 새 런처 업데이트가 있습니다.",
    "E-Sys is already running": "E-Sys가 이미 실행 중입니다",
    "Start E-Sys": "E-Sys 실행",
    "Start E-Sys (clean boot)": "E-Sys 클린 실행",
    "E-Sys closed.": "E-Sys가 종료되었습니다.",
    "E-Sys started": "E-Sys 실행됨",
    "BimmerCode Backup Editor started.": "BimmerCode 백업 편집기를 실행했습니다.",
    "Select a backup on the left.": "왼쪽에서 백업을 선택하세요.",
    "Refresh": "새로 고침",
    "Diff 2 selected backups": "선택한 백업 2개 비교",
    "Check originals": "원본 검사",
    "Open out folder": "결과 폴더 열기",
    "Import new backups from source folder": "원본 폴더에서 새 백업 가져오기",
    "Backups (ctrl-click two for Diff)": "백업 (Ctrl 키를 누르고 두 개를 선택해 비교)",
    "Search": "검색",
    "Group": "그룹",
    "named only": "이름이 있는 항목만",
    "staged only": "변경 예약 항목만",
    "Apply filter": "필터 적용",
    "Values (* = current, double-click to stage)": "값 (* = 현재 값, 더블 클릭하여 적용 예약)",
    "Stage selected value": "선택한 값 적용 예약",
    "Custom value (hex, e.g. 01000B5A... or 01, 00, 0B, 5A, ...)": "사용자 지정 값 (16진수)",
    "allow values outside the CAFD's list": "CAFD 목록에 없는 값도 허용",
    "Stage custom": "사용자 값 예약",
    "Staged changes (for the loaded backup)": "적용 예약된 변경 사항 (불러온 백업)",
    "Remove": "제거",
    "Clear all": "모두 지우기",
    "Write new backup": "새 백업 저장",
    "Discard staged changes?": "예약된 변경 사항을 취소할까요?",
    "The definitions for your backups aren't ready yet.": "백업용 정의 파일이 아직 준비되지 않았습니다.",
    "Not in definition DB": "정의 DB에 없음",
    "Not editable": "편집할 수 없음",
    "SYSTEM datagroup (signature) - not editable": "SYSTEM 데이터 그룹 (서명 영역) - 편집 불가",
    "SYSTEM (signature) datagroups can't be edited.": "SYSTEM(서명) 데이터 그룹은 편집할 수 없습니다.",
    "Invalid value": "잘못된 값",
    "Select a parameter first.": "먼저 매개변수를 선택하세요.",
    "Type or paste a value into the custom value box first.": "사용자 지정 값 입력란에 값을 입력하거나 붙여넣으세요.",
    "Nothing to write": "저장할 내용이 없습니다",
    "Load a backup and stage at least one change.": "백업을 불러온 후 하나 이상의 변경 사항을 예약하세요.",
    "Write new backup?": "새 백업을 저장할까요?",
    "Write failed": "저장 실패",
    "New backup written": "새 백업 저장 완료",
    "Diff": "비교",
    "Ctrl-click exactly two backups (same ECU / CAFD version).": "동일한 ECU/CAFD 버전의 백업 두 개를 Ctrl 키로 선택하세요.",
    "Import": "가져오기",
    "Discard": "취소",
    "folder": "폴더",
    "status": "상태",
    "English": "영어",
    "German (Deutsch)": "독일어 (Deutsch)",
    "Clean boot": "클린 실행",
    "Name Injection": "이름 주입",
    "Build labels on demand": "설명 필요 시 생성",
    "Additional Utilities": "추가 도구",
    "FA / SVT auto-backup": "FA / SVT 자동 백업",
    "E-Sys default (its own UI.Scale)": "E-Sys 기본값 (UI.Scale 설정 사용)",
    "1 - no scaling": "1 - 배율 사용 안 함",
    "E-Sys default (its own language setting)": "E-Sys 기본값 (자체 언어 설정)"
}

_TRANSLATIONS.update({
    "Launch options: all features on (from the next E-Sys start)":"실행 옵션: 모든 기능 켜짐 (다음 E-Sys 실행부터 적용)",
    "Clean boot (troubleshooting)":"클린 실행 (문제 해결)",
    "Turn all features on":"모든 기능 켜기",
    "Open logs folder":"로그 폴더 열기",
    "Clear":"지우기",
    "Chassis lookup: main series and E-Sys connection target":"차종 코드 조회: 메인 시리즈 및 E-Sys 연결 대상",
    "Choose your chassis code":"차종 코드 선택",
    "No chassis list yet: Check for updates brings data\\fa":"차종 목록이 없습니다. 업데이트 확인을 눌러 데이터를 가져오세요.",
    "All features on":"모든 기능 켜짐",
    "Off: ":"꺼짐: ",
    "Update definitions":"정의 파일 업데이트",
    "Update launcher":"런처 업데이트",
    "Launcher up to date":"런처가 최신 상태입니다",
    "Launcher updates off":"런처 업데이트가 꺼져 있습니다",
    "E-Sys is already running":"E-Sys가 이미 실행 중입니다",
    "Refresh":"새로 고침",
    "Diff 2 selected backups":"선택한 백업 2개 비교",
    "Check originals":"원본 검사",
    "Open out folder":"결과 폴더 열기",
    "Import new backups from source folder":"원본 폴더에서 새 백업 가져오기",
    "Backups (ctrl-click two for Diff)":"백업 (Ctrl 키를 누르고 두 개를 선택해 비교)",
    "Search":"검색",
    "Group":"그룹",
    "named only":"이름이 있는 항목만",
    "staged only":"변경 예약 항목만",
    "Apply filter":"필터 적용",
    "Values (* = current, double-click to stage)":"값 (* = 현재 값, 더블 클릭하여 적용 예약)",
    "Stage selected value":"선택한 값 적용 예약",
    "allow values outside the CAFD's list":"CAFD 목록에 없는 값도 허용",
    "Stage custom":"사용자 값 예약",
    "Staged changes (for the loaded backup)":"적용 예약된 변경 사항 (불러온 백업)",
    "Remove":"제거",
    "Clear all":"모두 지우기",
    "Write new backup":"새 백업 저장",
    "Discard staged changes?":"예약된 변경 사항을 취소할까요?",
    "Not in definition DB":"정의 DB에 없음",
    "Not editable":"편집할 수 없음",
    "SYSTEM datagroup (signature) - not editable":"SYSTEM 데이터 그룹 (서명 영역) - 편집 불가",
    "Invalid value":"잘못된 값",
    "Select a parameter first.":"먼저 매개변수를 선택하세요.",
    "Type or paste a value into the custom value box first.":"사용자 지정 값 입력란에 값을 입력하거나 붙여넣으세요.",
    "Nothing to write":"저장할 내용이 없습니다",
    "Load a backup and stage at least one change.":"백업을 불러온 후 하나 이상의 변경 사항을 예약하세요.",
    "Write new backup?":"새 백업을 저장할까요?",
    "Write failed":"저장 실패",
    "New backup written":"새 백업 저장 완료",
    "Ctrl-click exactly two backups (same ECU / CAFD version).":"동일한 ECU/CAFD 버전의 백업 두 개를 Ctrl 키로 선택하세요.",
    "English":"영어",
    "German (Deutsch)":"독일어 (Deutsch)",
    "E-Sys default (its own language setting)":"E-Sys 기본값 (자체 언어 설정)",
    "Start E-Sys":"E-Sys 실행",
    "Build labels on demand":"설명 필요 시 생성",
    "Name Injection":"이름 주입",
    "Additional Utilities":"추가 도구",
    "FA / SVT auto-backup":"FA / SVT 자동 백업",
})
_TRANSLATIONS.update({
    "Appearance": "화면 테마",
    "Color theme": "색상 테마",
    "Applies immediately and is saved automatically.": "즉시 적용되며 자동 저장됩니다.",
    "System default": "시스템 기본값",
    "Light": "라이트",
    "Dark": "다크",
    "Midnight": "미드나이트",
    "Graphite": "그라파이트",
    "Ocean": "오션",
    "ESYS_OpenLauncher_Free": "ESYS_OpenLauncher_Free",
})

_FRAGMENTS = [
    [
        "Start E-Sys or BimmerCode Backup Editor",
        "E-Sys 또는 BimmerCode 백업 편집기 실행"
    ],
    [
        "E-Sys started with a clean boot",
        "E-Sys를 클린 실행했습니다"
    ],
    [
        "E-Sys started with ESYS_OpenLauncher_Free",
        "E-Sys를 ESYS_OpenLauncher_Free 기능과 함께 실행했습니다"
    ],
    [
        "An E-Sys window is already open. Two E-Sys instances can conflict (PsdZ). Start another one anyway?",
        "E-Sys 창이 이미 열려 있습니다. E-Sys를 두 개 실행하면 PsdZ 충돌이 발생할 수 있습니다. 그래도 실행할까요?"
    ],
    [
        "Close E-Sys first",
        "먼저 E-Sys를 종료하세요"
    ],
    [
        "Wait for the current task to finish first.",
        "현재 작업이 끝날 때까지 기다리세요."
    ],
    [
        "Update available",
        "업데이트 가능"
    ],
    [
        "up to date",
        "최신 상태"
    ],
    [
        "Installed",
        "설치됨"
    ],
    [
        "Available",
        "사용 가능"
    ],
    [
        "FAILED",
        "실패"
    ],
    [
        "ERROR",
        "오류"
    ],
    [
        "DONE",
        "완료"
    ],
    [
        "E-SYS STARTED",
        "E-Sys 실행됨"
    ],
    [
        "SETTINGS SAVED",
        "설정 저장됨"
    ],
    [
        "SHORTCUT CREATED",
        "바로가기 생성됨"
    ],
    [
        "Check for updates",
        "업데이트 확인"
    ],
    [
        "Check for launcher update",
        "런처 업데이트 확인"
    ],
    [
        "Launcher update check",
        "런처 업데이트 확인"
    ],
    [
        "Update check",
        "업데이트 확인"
    ],
    [
        "Update now?",
        "지금 업데이트할까요?"
    ],
    [
        "Continue?",
        "계속할까요?"
    ],
    [
        "Confirm",
        "확인"
    ],
    [
        "Nothing is lost",
        "데이터는 삭제되지 않습니다"
    ],
    [
        "Your workspace and settings are kept.",
        "작업 폴더와 설정은 유지됩니다."
    ],
    [
        "Your workspace and config.json are not touched.",
        "작업 폴더와 config.json은 변경되지 않습니다."
    ],
    [
        "Start E-Sys",
        "E-Sys 실행"
    ],
    [
        "BimmerCode Backup Editor",
        "BimmerCode 백업 편집기"
    ],
    [
        "Set the E-Sys folder first",
        "먼저 E-Sys 폴더를 지정하세요"
    ],
    [
        "This file can't be used as the ISTA DiagDocDb",
        "이 파일은 ISTA DiagDocDb로 사용할 수 없습니다"
    ],
    [
        "This is optional",
        "선택 사항입니다"
    ],
    [
        "The source is not changed",
        "원본 파일은 변경되지 않습니다"
    ],
    [
        "A NEW backup is written to out\\ (the source is not changed). Continue?",
        "새 백업은 out\\ 폴더에 저장되며 원본은 변경되지 않습니다. 계속할까요?"
    ],
    [
        "Select a backup on the left.",
        "왼쪽에서 백업을 선택하세요."
    ],
    [
        "No stable release was found. Check again later.",
        "정식 버전을 찾지 못했습니다. 나중에 다시 확인하세요."
    ],
    [
        "There's no preview newer than this version right now. Check again later.",
        "현재 버전보다 새로운 미리보기 버전이 없습니다. 나중에 다시 확인하세요."
    ],
    [
        "Launcher up to date",
        "런처가 최신 상태입니다"
    ],
    [
        "Definitions up to date",
        "정의 파일이 최신 상태입니다"
    ],
    [
        "Working...",
        "작업 중..."
    ],
    [
        "Ready.",
        "준비 완료."
    ],
    [
        "Ready",
        "준비"
    ],
    [
        "Launch option:",
        "실행 옵션:"
    ],
    [
        "from the next E-Sys start",
        "다음 E-Sys 실행부터 적용"
    ],
    [
        "Clean boot: E-Sys.bat as it is",
        "클린 실행: E-Sys.bat 원본 그대로 실행"
    ],
    [
        "Off:",
        "꺼짐:"
    ],
    [
        "Settings saved to config.json",
        "config.json에 설정을 저장했습니다"
    ],
    [
        "ISTA DiagDocDb:",
        "ISTA DiagDocDb:"
    ],
    [
        "Builds use the shipped option titles instead.",
        "내장된 옵션 설명을 사용합니다."
    ],
    [
        "This file can't be used as the ISTA DiagDocDb:",
        "이 파일은 ISTA DiagDocDb로 사용할 수 없습니다:"
    ],
    [
        "It's optional:",
        "선택 사항:"
    ],
    [
        "Clear the field if you don't have a decrypted copy.",
        "복호화된 파일이 없다면 입력란을 비워두세요."
    ],
    [
        "Found",
        "찾음"
    ],
    [
        "Not found",
        "찾을 수 없음"
    ],
    [
        "Set the E-Sys folder in Settings",
        "설정에서 E-Sys 폴더를 지정하세요"
    ],
    [
        "CAFDs",
        "CAFD 항목"
    ],
    [
        "CAFD versions from your backups",
        "백업에서 확인한 CAFD 버전"
    ],
    [
        "Definitions built",
        "정의 파일 생성 완료"
    ],
    [
        "Built when you open it",
        "열 때 생성"
    ],
    [
        "E-Sys ",
        "E-Sys "
    ],
    [
        "main series",
        "메인 시리즈"
    ],
    [
        "Launch E-Sys",
        "E-Sys 실행"
    ],
    [
        "Installed launcher:",
        "설치된 런처:"
    ],
    [
        "Available:",
        "사용 가능:"
    ],
    [
        "Available",
        "사용 가능"
    ],
    [
        "Installed",
        "설치됨"
    ],
    [
        "new commit(s)",
        "개의 새 커밋"
    ],
    [
        "edited file(s)",
        "개의 수정된 파일"
    ],
    [
        "local commit(s)",
        "개의 로컬 커밋"
    ],
    [
        "update available",
        "업데이트 가능"
    ],
    [
        "Launcher: installed",
        "런처: 설치 버전"
    ],
    [
        "Launcher update check:",
        "런처 업데이트 확인:"
    ],
    [
        "Definitions: installed",
        "정의 파일: 설치 버전"
    ],
    [
        "Update check:",
        "업데이트 확인:"
    ],
    [
        "FAILED:",
        "실패:"
    ],
    [
        "UPDATE FAILED:",
        "업데이트 실패:"
    ],
    [
        "LAUNCHER UPDATE FAILED:",
        "런처 업데이트 실패:"
    ],
    [
        "E-Sys closed.",
        "E-Sys가 종료되었습니다."
    ],
    [
        "BimmerCode Backup Editor started.",
        "BimmerCode 백업 편집기를 실행했습니다."
    ],
    [
        "Shortcut created:",
        "바로가기 생성:"
    ],
    [
        "could not create the shortcut",
        "바로가기를 만들 수 없습니다"
    ],
    [
        "Select a parameter first.",
        "먼저 매개변수를 선택하세요."
    ],
    [
        "Type or paste a value into the custom value box first.",
        "사용자 지정 값 입력란에 값을 입력하거나 붙여넣으세요."
    ],
    [
        "Staged ",
        "변경 예약: "
    ],
    [
        "Nothing to write",
        "저장할 내용이 없습니다"
    ],
    [
        "Load a backup and stage at least one change.",
        "백업을 불러온 후 하나 이상의 변경 사항을 예약하세요."
    ],
    [
        "Write failed",
        "저장 실패"
    ],
    [
        "New backup written",
        "새 백업 저장 완료"
    ],
    [
        "Import new backups",
        "새 백업 가져오기"
    ],
    [
        "Discard staged changes?",
        "예약된 변경 사항을 취소할까요?"
    ],
    [
        "The definitions for your backups aren't ready yet.",
        "백업용 정의 파일이 아직 준비되지 않았습니다."
    ],
    [
        "Not in definition DB",
        "정의 DB에 없음"
    ],
    [
        "Not editable",
        "편집할 수 없음"
    ],
    [
        "SYSTEM (signature) datagroups can't be edited.",
        "SYSTEM(서명) 데이터 그룹은 편집할 수 없습니다."
    ],
    [
        "Invalid value",
        "잘못된 값"
    ],
    [
        "Nothing to stage.",
        "예약할 변경 사항이 없습니다."
    ],
    [
        "Write new backup?",
        "새 백업을 저장할까요?"
    ],
    [
        "Source:",
        "원본:"
    ],
    [
        "Continue?",
        "계속할까요?"
    ],
    [
        "Refresh",
        "새로 고침"
    ],
    [
        "Open out folder",
        "결과 폴더 열기"
    ],
    [
        "Check originals",
        "원본 검사"
    ],
    [
        "Diff",
        "비교"
    ],
    [
        "Search",
        "검색"
    ],
    [
        "Group",
        "그룹"
    ],
    [
        "Apply filter",
        "필터 적용"
    ],
    [
        "Remove",
        "제거"
    ],
    [
        "Clear all",
        "모두 지우기"
    ],
    [
        "Write new backup",
        "새 백업 저장"
    ],
    [
        "Import",
        "가져오기"
    ],
    [
        "Your definitions were made by another ESYS_OpenLauncher_Free or definitions version:",
        "다른 ESYS_OpenLauncher_Free 또는 다른 정의 파일 버전으로 생성된 정의입니다:"
    ],
    [
        "applying the installed names to them",
        "설치된 이름 정보를 적용합니다"
    ],
    [
        "Start E-Sys is available again when this is done",
        "작업이 끝나면 E-Sys 실행을 다시 사용할 수 있습니다"
    ],
    [
        "press Apply names to retry",
        "다시 시도하려면 이름 적용을 누르세요"
    ],
    [
        "You changed or added",
        "다음 항목을 변경하거나 추가했습니다:"
    ],
    [
        "file(s) in names/definitions/data",
        "개 파일 (names/definitions/data 폴더)"
    ],
    [
        "They will be backed up to",
        "다음 위치에 백업됩니다:"
    ],
    [
        "and replaced by the published versions. Continue?",
        "공개된 버전으로 교체됩니다. 계속할까요?"
    ],
    [
        "UPDATE FAILED",
        "업데이트 실패"
    ],
    [
        "Launcher: installed",
        "런처: 설치됨"
    ],
    [
        "Launcher (git clone):",
        "런처 (Git 복제본):"
    ],
    [
        "If the clone has local edits or commits, Force update saves them and updates anyway.",
        "Git 복제본에 로컬 수정 또는 커밋이 있으면 강제 업데이트 시 백업한 뒤 업데이트합니다."
    ],
    [
        "Close E-Sys first:",
        "먼저 E-Sys를 종료하세요:"
    ],
    [
        "it runs ESYS_OpenLauncher_Free's files from this install, and the update replaces them.",
        "E-Sys가 현재 설치 폴더의 ESYS_OpenLauncher_Free 파일을 사용 중이며 업데이트 시 해당 파일이 교체됩니다."
    ],
    [
        "Restarting ESYS_OpenLauncher_Free on the updated code...",
        "업데이트된 코드로 런처를 다시 시작합니다..."
    ],
    [
        "Force update now?",
        "지금 강제 업데이트할까요?"
    ],
    [
        "uncommitted changes are saved to a git stash",
        "커밋되지 않은 변경 사항은 Git stash에 저장됩니다"
    ],
    [
        "local commits are saved to a branch named",
        "로컬 커밋은 다음 이름의 브랜치에 보관됩니다:"
    ],
    [
        "Confirm, back up edited shared files, then run setup for this folder",
        "수정된 공용 파일을 백업한 후 이 폴더에 설치 프로그램을 실행합니다"
    ],
    [
        "ESYS_OpenLauncher_Free closes and",
        "런처를 종료하고"
    ],
    [
        "is installed into",
        "다음 위치에 설치합니다:"
    ],
    [
        "starts again when it's done.",
        "완료되면 다시 시작합니다."
    ],
    [
        "Backed up",
        "백업 완료"
    ],
    [
        "edited file(s) to",
        "개의 수정된 파일을 다음 위치에 백업했습니다:"
    ],
    [
        "To come back: Updates > Back to stable",
        "복귀 방법: 업데이트 > 정식 버전으로 복귀"
    ],
    [
        "This switches the git clone in",
        "다음 위치의 Git 복제본을 전환합니다:"
    ],
    [
        "Looking for the preview:",
        "미리보기 버전 확인 중:"
    ],
    [
        "Looking for the stable release:",
        "정식 버전 확인 중:"
    ],
    [
        "Go back to stable now?",
        "지금 정식 버전으로 돌아갈까요?"
    ],
    [
        "You don't need a full build anymore.",
        "이제 전체 생성 작업은 필요하지 않습니다."
    ],
    [
        "Build labels on demand is off in Launch options",
        "실행 옵션에서 '설명 필요 시 생성'이 꺼져 있습니다"
    ],
    [
        "A full build reads every CAFD in your psdzdata for one main series and can take half an hour or more.",
        "전체 생성은 메인 시리즈의 psdzdata에 있는 모든 CAFD를 읽으며 30분 이상 걸릴 수 있습니다."
    ],
    [
        "Run a full build anyway?",
        "그래도 전체 생성을 실행할까요?"
    ],
    [
        "Set the E-Sys folder first (it is used to decrypt your psdzdata).",
        "먼저 E-Sys 폴더를 지정하세요 (psdzdata 복호화에 사용됩니다)."
    ],
    [
        "Clean boot needs",
        "클린 실행에는 다음 파일이 필요합니다:"
    ],
    [
        "which doesn't exist in this E-Sys folder.",
        "이 E-Sys 폴더에 파일이 없습니다."
    ],
    [
        "Long blocks (light curves, staging data) are shortened in tables; the details pane has them in full.",
        "긴 데이터 블록(라이트 커브, 스테이징 데이터)은 표에서 축약되며 상세 창에서 전체 내용을 확인할 수 있습니다."
    ],
    [
        "Preparing definitions for your backups ...",
        "백업에 필요한 정의 파일을 준비하는 중..."
    ],
    [
        "New backups keep the source backup's signature block.",
        "새 백업은 원본 백업의 서명 블록을 유지합니다."
    ],
    [
        "Restore one low-risk change first (see docs/BC_EDITOR.md).",
        "먼저 위험도가 낮은 변경 하나로 테스트하세요 (docs/BC_EDITOR.md 참고)."
    ],
    [
        "Originals are never modified.",
        "원본 파일은 절대 수정하지 않습니다."
    ],
    [
        "Show the result of a staging action in the status line (red = refused, green = staged).",
        "변경 예약 결과를 상태 표시줄에 표시합니다 (빨강 = 거부, 초록 = 예약됨)."
    ],
    [
        "Start with a roomy details/staging pane (~600 px) instead of an equal-weight split.",
        "동일한 비율 대신 상세/변경 예약 영역을 약 600px로 넓게 표시합니다."
    ],
    [
        "Custom value (hex, e.g. 01000B5A... or 01, 00, 0B, 5A, ...)",
        "사용자 지정 값 (16진수, 예: 01000B5A 또는 01, 00, 0B, 5A 등)"
    ],
    [
        "Value",
        "값"
    ],
    [
        "Import new backups from source folder",
        "원본 폴더에서 새 백업 가져오기"
    ],
    ["GitHub latest", "GitHub 최신 커밋"],
    ["Launcher: installed", "런처 설치 버전:"],
    ["Installed launcher:", "설치된 런처:"],
    ["Available:", "최신 버전:"],
    ["update available (Updates > Update launcher)", "업데이트 가능 (업데이트 > 런처 업데이트)"],
    ["new commit(s)", "개의 새 커밋"],
    ["Launcher (git clone):", "런처 (Git 복제본):"],
    ["origin/", "원격 저장소/"],
    ["Update launcher", "런처 업데이트"],
    ["Check for launcher update", "런처 업데이트 확인"],
    ["Launcher up to date", "런처가 최신 상태입니다"],
    ["GitHub 최신 커밋", "GitHub 최신 커밋"],
    ["BMW 진단 · 코딩 런처", "BMW 진단 · 코딩 런처"]
]

# A symbol in front of a caption ("▶  Start E-Sys", "⌂   Home", "▾  Launch options") is kept; the rest is translated.
_PREFIX = re.compile(r"^([▶▸▾⌂⚙≡✓✗•]\s*)(\S.*)$", re.S)


def _table():
    return _TRANSLATIONS if LANGUAGE == "ko" else _LOCALE_TRANSLATIONS.get(LANGUAGE, {})


def _lookup(value, table):
    """Whole-text lookup; the settings page shows some help texts with their first letter capitalised."""
    if value in table:
        return table[value]
    first = value[:1]
    if first.isupper() and first.lower() + value[1:] in table:
        hit = table[first.lower() + value[1:]]
        return hit[:1].upper() + hit[1:]
    if first.islower() and first.upper() + value[1:] in table:
        return table[first.upper() + value[1:]]
    return None


def tr(value):
    if not isinstance(value, str) or not value.strip() or LANGUAGE == "en":
        return value
    hit = _lookup(value, _table())
    if hit is not None:
        return hit
    m = _PREFIX.match(value)
    if m:
        rest = tr(m.group(2))
        if rest != m.group(2):
            return m.group(1) + rest
    if "\n" in value:
        return "\n".join(tr(line) for line in value.split("\n"))
    if value.startswith("Off: "):                     # launch options that are off: "Off: Name Injection, ..."
        return _apply_fragments("Off: ") + ", ".join(tr(x) for x in value[5:].split(", "))
    for rx, templates in _PATTERNS.get(LANGUAGE, ()):
        m = rx.match(value)
        if m:
            return m.expand(templates)
    return _apply_fragments(value)


def _apply_fragments(value):
    out = value
    pieces = (_FRAGMENTS + _LOCALE_FRAGMENTS.get("ko", [])) if LANGUAGE == "ko" else _LOCALE_FRAGMENTS.get(LANGUAGE, [])
    for source, target in sorted(pieces, key=lambda pair: len(pair[0]), reverse=True):
        if source in out:
            out = out.replace(source, target)
    return out

def install():
    """Translate Tk/ttk widget captions, Tk variables, text widgets and message boxes."""
    if getattr(tk, "_esys_ko_installed", False):
        return
    tk._esys_ko_installed = True

    original_options = tk.Misc._options
    def _translate_option_map(options):
        if not isinstance(options, dict):
            return options
        options = dict(options)
        for key in ("text", "title", "label", "message", "prompt"):
            if isinstance(options.get(key), str):
                options[key] = tr(options[key])
        if isinstance(options.get("values"), (tuple, list)):
            options["values"] = tuple(tr(item) if isinstance(item, str) else item
                                      for item in options["values"])
        return options

    def translated_options(self, cnf, kw=None):
        # Tkinter passes most widget options in the first positional argument
        # (cnf), not kw. The previous wrapper translated kw only, leaving the
        # majority of ttk labels in English.
        cnf = _translate_option_map(cnf)
        kw = _translate_option_map(kw)
        return original_options(self, cnf, kw)
    tk.Misc._options = translated_options

    # ttk.Treeview headings/columns bypass Misc._options in some Tk versions.
    try:
        original_heading = ttk.Treeview.heading
        def translated_heading(self, column, option=None, **kw):
            if isinstance(option, dict):
                option = _translate_option_map(option)
            if isinstance(kw.get("text"), str):
                kw["text"] = tr(kw["text"])
            return original_heading(self, column, option, **kw)
        ttk.Treeview.heading = translated_heading
        original_insert = ttk.Treeview.insert
        def translated_tree_insert(self, parent, index, iid=None, **kw):
            if isinstance(kw.get("text"), str):
                kw["text"] = tr(kw["text"])
            if isinstance(kw.get("values"), (tuple, list)):
                kw["values"] = tuple(tr(v) if isinstance(v, str) else v for v in kw["values"])
            return original_insert(self, parent, index, iid=iid, **kw)
        ttk.Treeview.insert = translated_tree_insert
        original_item = ttk.Treeview.item
        def translated_tree_item(self, item, option=None, **kw):
            if isinstance(option, dict):
                option = _translate_option_map(option)
            if isinstance(kw.get("text"), str):
                kw["text"] = tr(kw["text"])
            if isinstance(kw.get("values"), (tuple, list)):
                kw["values"] = tuple(tr(v) if isinstance(v, str) else v for v in kw["values"])
            return original_item(self, item, option, **kw)
        ttk.Treeview.item = translated_tree_item
        original_column = ttk.Treeview.column
        def translated_column(self, column, option=None, **kw):
            if isinstance(option, dict):
                option = _translate_option_map(option)
            if isinstance(kw.get("text"), str):
                kw["text"] = tr(kw["text"])
            return original_column(self, column, option, **kw)
        ttk.Treeview.column = translated_column
    except Exception:
        pass

    # Notebook tab captions are set through tab(), not widget configure().
    try:
        original_tab = ttk.Notebook.tab
        def translated_tab(self, tab_id, option=None, **kw):
            if isinstance(option, dict):
                option = _translate_option_map(option)
            if isinstance(kw.get("text"), str):
                kw["text"] = tr(kw["text"])
            return original_tab(self, tab_id, option, **kw)
        ttk.Notebook.tab = translated_tab
    except Exception:
        pass

    original_string_init = tk.StringVar.__init__
    def translated_string_init(self, *args, **kwargs):
        # Python 3.15 no longer exposes tkinter._default. Avoid referencing
        # Tkinter's private sentinel and only translate an explicitly supplied value.
        args = list(args)
        if len(args) >= 2 and isinstance(args[1], str):
            args[1] = tr(args[1])
        if isinstance(kwargs.get("value"), str):
            kwargs["value"] = tr(kwargs["value"])
        return original_string_init(self, *args, **kwargs)
    tk.StringVar.__init__ = translated_string_init

    original_set = tk.Variable.set
    def translated_set(self, value):
        if isinstance(value, str):
            value = tr(value)
        return original_set(self, value)
    tk.Variable.set = translated_set

    original_title = tk.Wm.title
    def translated_title(self, string=None):
        if isinstance(string, str):
            string = tr(string)
        return original_title(self, string) if string is not None else original_title(self)
    tk.Wm.title = translated_title

    original_listbox_insert = tk.Listbox.insert
    def translated_listbox_insert(self, index, *elements):
        return original_listbox_insert(self, index, *[tr(v) if isinstance(v, str) else v for v in elements])
    tk.Listbox.insert = translated_listbox_insert

    original_insert = tk.Text.insert
    def translated_insert(self, index, chars, *args):
        if isinstance(chars, str):
            chars = tr(chars)
        return original_insert(self, index, chars, *args)
    tk.Text.insert = translated_insert

    for name in ("showinfo", "showwarning", "showerror", "askyesno", "askokcancel", "askretrycancel", "askquestion"):
        original = getattr(messagebox, name)
        def make_wrapper(fn):
            def wrapper(title=None, message=None, *args, **kwargs):
                return fn(tr(title), tr(message), *args, **kwargs)
            return wrapper
        setattr(messagebox, name, make_wrapper(original))


# Additional strings used in menus, status cards and launch-option descriptions.
_TRANSLATIONS.update({
    "Launch": "실행",
    "E-SYS": "E-Sys",
    "E-SYS LABELS": "E-Sys 설명",
    "BACKUP EDITOR": "백업 편집기",
    "DEFINITIONS (NAMES)": "정의 파일 (이름)",
    "LAUNCHER": "런처",
    "Name Injection": "이름 주입",
    "Names and value labels in the CAF / FDL trees and the vehicle profile": "CAF / FDL 트리와 차량 프로필에 이름 및 값 설명 표시",
    "Build labels on demand": "필요할 때 설명 생성",
    "New CAFD versions are labelled in the background": "새 CAFD 버전을 백그라운드에서 자동으로 설명",
    "Additional Utilities": "추가 도구",
    "Compare NCD, Cheat Sheet, FDL Cheat Address, FA Helper and DTC in E-Sys's navigation bar": "E-Sys 탐색 메뉴에서 NCD 비교, 치트시트, FDL 치트 주소, FA 도우미 및 DTC 사용",
    "FA / SVT auto-backup": "FA / SVT 자동 백업",
    "Copies every FA / SVT read from the car to FA\\FABak and SVT\\SVTBak": "차량에서 읽은 모든 FA / SVT를 FA\\FABak 및 SVT\\SVTBak에 자동 복사",
    "Clean boot": "클린 실행",
    "on": "켜짐",
    "off": "꺼짐",
    "source checkout": "소스 코드 실행",
    "ESYS_OpenLauncher_Free is free. If you paid for it, ask for a refund and download the verified release from GitHub.": "ESYS_OpenLauncher_Free는 무료입니다. 유료로 구매했다면 환불을 요청하고 GitHub에서 공식 파일을 다운로드하세요.",
    "Not needed: E-Sys and the BC Backup Editor build on demand": "필요하지 않음: E-Sys와 백업 편집기가 필요한 항목을 자동 생성합니다",
    "After editing names": "이름 파일을 수정한 후 실행하세요",
    "Before you contribute": "기여 파일을 제출하기 전에 실행하세요",
})


_TRANSLATIONS.update({"UI language": "언어 선택"})

_LOCALE_TRANSLATIONS.setdefault("ja", {}).update({
    "Last installed/updated:": "最終インストール／更新：",
    "BimmerCode Backup Editor": "BimmerCode バックアップエディター",
    "Start E-Sys": "E-Sys を起動",
    "Definitions": "定義",
    "Build definitions": "定義を作成",
    "Apply names": "名前を適用",
    "Check contributions": "投稿を確認",
    "Updates": "更新",
    "Check for updates": "更新を確認",
    "Update now": "今すぐ更新",
    "Check for launcher update": "ランチャーの更新を確認",
    "Force update": "強制更新",
    "Back to stable": "安定版に戻す",
    "Try the preview": "プレビュー版を試す",
    "Paths": "パス",
    "Options": "オプション",
    "Appearance": "外観",
    "Color theme": "カラーテーマ",
    "Save settings": "設定を保存",
    "UI language": "表示言語",
    "Browse": "参照",
    "Open logs folder": "ログフォルダーを開く",
    "Clear": "クリア",
    "Refresh": "更新",
    "Search": "検索",
    "Group": "グループ",
    "Import": "インポート",
    "Remove": "削除",
    "Clear all": "すべてクリア",
    "Write new backup": "新しいバックアップを書き込む",
    "Diff": "差分",
    "Ready.": "準備完了。",
    "Working...": "処理中...",
    "Launcher up to date": "ランチャーは最新です",
    "E-Sys is already running": "E-Sys は既に実行中です",
    "Close E-Sys first": "先に E-Sys を終了してください",
    "Clean boot": "クリーン起動",
    "Desktop shortcut": "デスクトップショートカット",
    "Launch options": "起動オプション",
    "Turn all features on": "すべての機能を有効化",
    "All features on": "すべての機能が有効",
    "Settings saved to config.json": "config.json に設定を保存しました",
})

_LOCALE_TRANSLATIONS.setdefault("zh", {}).update({
    "Last installed/updated:": "上次安装/更新：",
    "BimmerCode Backup Editor": "BimmerCode 备份编辑器",
    "Start E-Sys": "启动 E-Sys",
    "Definitions": "定义",
    "Build definitions": "生成定义",
    "Apply names": "应用名称",
    "Check contributions": "检查贡献",
    "Updates": "更新",
    "Check for updates": "检查更新",
    "Update now": "立即更新",
    "Check for launcher update": "检查启动器更新",
    "Force update": "强制更新",
    "Back to stable": "返回稳定版",
    "Try the preview": "试用预览版",
    "Paths": "路径",
    "Options": "选项",
    "Appearance": "外观",
    "Color theme": "颜色主题",
    "Save settings": "保存设置",
    "UI language": "界面语言",
    "Browse": "浏览",
    "Open logs folder": "打开日志文件夹",
    "Clear": "清除",
    "Refresh": "刷新",
    "Search": "搜索",
    "Group": "分组",
    "Import": "导入",
    "Remove": "移除",
    "Clear all": "全部清除",
    "Write new backup": "写入新备份",
    "Diff": "比较",
    "Ready.": "就绪。",
    "Working...": "处理中...",
    "Launcher up to date": "启动器已是最新版本",
    "E-Sys is already running": "E-Sys 已在运行",
    "Close E-Sys first": "请先关闭 E-Sys",
    "Clean boot": "干净启动",
    "Desktop shortcut": "桌面快捷方式",
    "Launch options": "启动选项",
    "Turn all features on": "启用所有功能",
    "All features on": "所有功能已启用",
    "Settings saved to config.json": "设置已保存到 config.json",
})

_LOCALE_TRANSLATIONS.setdefault("es", {}).update({
    "Last installed/updated:": "Última instalación/actualización:",
    "BimmerCode Backup Editor": "Editor de copias de seguridad de BimmerCode",
    "Start E-Sys": "Iniciar E-Sys",
    "Definitions": "Definiciones",
    "Build definitions": "Crear definiciones",
    "Apply names": "Aplicar nombres",
    "Check contributions": "Comprobar contribuciones",
    "Updates": "Actualizaciones",
    "Check for updates": "Buscar actualizaciones",
    "Update now": "Actualizar ahora",
    "Check for launcher update": "Buscar actualización del lanzador",
    "Force update": "Forzar actualización",
    "Back to stable": "Volver a la versión estable",
    "Try the preview": "Probar la versión preliminar",
    "Paths": "Rutas",
    "Options": "Opciones",
    "Appearance": "Apariencia",
    "Color theme": "Tema de color",
    "Save settings": "Guardar configuración",
    "UI language": "Idioma de la interfaz",
    "Browse": "Examinar",
    "Open logs folder": "Abrir carpeta de registros",
    "Clear": "Limpiar",
    "Refresh": "Actualizar",
    "Search": "Buscar",
    "Group": "Grupo",
    "Import": "Importar",
    "Remove": "Eliminar",
    "Clear all": "Borrar todo",
    "Write new backup": "Escribir nueva copia",
    "Diff": "Diferencia",
    "Ready.": "Listo.",
    "Working...": "Trabajando...",
    "Launcher up to date": "El lanzador está actualizado",
    "E-Sys is already running": "E-Sys ya se está ejecutando",
    "Close E-Sys first": "Cierre E-Sys primero",
    "Clean boot": "Inicio limpio",
    "Desktop shortcut": "Acceso directo del escritorio",
    "Launch options": "Opciones de inicio",
    "Turn all features on": "Activar todas las funciones",
    "All features on": "Todas las funciones activadas",
    "Settings saved to config.json": "Configuración guardada en config.json",
})

_LOCALE_TRANSLATIONS.setdefault("fr", {}).update({
    "Last installed/updated:": "Dernière installation/mise à jour :",
    "BimmerCode Backup Editor": "Éditeur de sauvegarde BimmerCode",
    "Start E-Sys": "Démarrer E-Sys",
    "Definitions": "Définitions",
    "Build definitions": "Créer les définitions",
    "Apply names": "Appliquer les noms",
    "Check contributions": "Vérifier les contributions",
    "Updates": "Mises à jour",
    "Check for updates": "Rechercher des mises à jour",
    "Update now": "Mettre à jour",
    "Check for launcher update": "Rechercher une mise à jour du lanceur",
    "Force update": "Forcer la mise à jour",
    "Back to stable": "Revenir à la version stable",
    "Try the preview": "Essayer la préversion",
    "Paths": "Chemins",
    "Options": "Options",
    "Appearance": "Apparence",
    "Color theme": "Thème de couleur",
    "Save settings": "Enregistrer les paramètres",
    "UI language": "Langue de l’interface",
    "Browse": "Parcourir",
    "Open logs folder": "Ouvrir le dossier des journaux",
    "Clear": "Effacer",
    "Refresh": "Actualiser",
    "Search": "Rechercher",
    "Group": "Groupe",
    "Import": "Importer",
    "Remove": "Supprimer",
    "Clear all": "Tout effacer",
    "Write new backup": "Écrire une nouvelle sauvegarde",
    "Diff": "Différence",
    "Ready.": "Prêt.",
    "Working...": "Traitement...",
    "Launcher up to date": "Le lanceur est à jour",
    "E-Sys is already running": "E-Sys est déjà en cours d’exécution",
    "Close E-Sys first": "Fermez d’abord E-Sys",
    "Clean boot": "Démarrage propre",
    "Desktop shortcut": "Raccourci sur le bureau",
    "Launch options": "Options de démarrage",
    "Turn all features on": "Activer toutes les fonctions",
    "All features on": "Toutes les fonctions activées",
    "Settings saved to config.json": "Paramètres enregistrés dans config.json",
})

_LOCALE_TRANSLATIONS.setdefault("ru", {}).update({
    "Last installed/updated:": "Последняя установка/обновление:",
    "BimmerCode Backup Editor": "Редактор резервных копий BimmerCode",
    "Start E-Sys": "Запустить E-Sys",
    "Definitions": "Определения",
    "Build definitions": "Создать определения",
    "Apply names": "Применить имена",
    "Check contributions": "Проверить материалы",
    "Updates": "Обновления",
    "Check for updates": "Проверить обновления",
    "Update now": "Обновить сейчас",
    "Check for launcher update": "Проверить обновление загрузчика",
    "Force update": "Принудительное обновление",
    "Back to stable": "Вернуться к стабильной версии",
    "Try the preview": "Попробовать предварительную версию",
    "Paths": "Пути",
    "Options": "Параметры",
    "Appearance": "Внешний вид",
    "Color theme": "Цветовая тема",
    "Save settings": "Сохранить настройки",
    "UI language": "Язык интерфейса",
    "Browse": "Обзор",
    "Open logs folder": "Открыть папку журналов",
    "Clear": "Очистить",
    "Refresh": "Обновить",
    "Search": "Поиск",
    "Group": "Группа",
    "Import": "Импорт",
    "Remove": "Удалить",
    "Clear all": "Очистить всё",
    "Write new backup": "Записать новую копию",
    "Diff": "Сравнение",
    "Ready.": "Готово.",
    "Working...": "Выполняется...",
    "Launcher up to date": "Загрузчик обновлён",
    "E-Sys is already running": "E-Sys уже запущен",
    "Close E-Sys first": "Сначала закройте E-Sys",
    "Clean boot": "Чистый запуск",
    "Desktop shortcut": "Ярлык на рабочем столе",
    "Launch options": "Параметры запуска",
    "Turn all features on": "Включить все функции",
    "All features on": "Все функции включены",
    "Settings saved to config.json": "Настройки сохранены в config.json",
})

_LOCALE_TRANSLATIONS.setdefault("de", {}).update({
    "Last installed/updated:": "Zuletzt installiert/aktualisiert:",
    "BimmerCode Backup Editor": "BimmerCode-Backup-Editor",
    "Start E-Sys": "E-Sys starten",
    "Definitions": "Definitionen",
    "Build definitions": "Definitionen erstellen",
    "Apply names": "Namen anwenden",
    "Check contributions": "Beiträge prüfen",
    "Updates": "Updates",
    "Check for updates": "Nach Updates suchen",
    "Update now": "Jetzt aktualisieren",
    "Check for launcher update": "Launcher-Update suchen",
    "Force update": "Update erzwingen",
    "Back to stable": "Zur stabilen Version",
    "Try the preview": "Vorschau testen",
    "Paths": "Pfade",
    "Options": "Optionen",
    "Appearance": "Darstellung",
    "Color theme": "Farbschema",
    "Save settings": "Einstellungen speichern",
    "UI language": "Oberflächensprache",
    "Browse": "Durchsuchen",
    "Open logs folder": "Protokollordner öffnen",
    "Clear": "Leeren",
    "Refresh": "Aktualisieren",
    "Search": "Suchen",
    "Group": "Gruppe",
    "Import": "Importieren",
    "Remove": "Entfernen",
    "Clear all": "Alles löschen",
    "Write new backup": "Neues Backup schreiben",
    "Diff": "Vergleich",
    "Ready.": "Bereit.",
    "Working...": "Wird ausgeführt...",
    "Launcher up to date": "Launcher ist aktuell",
    "E-Sys is already running": "E-Sys läuft bereits",
    "Close E-Sys first": "E-Sys zuerst schließen",
    "Clean boot": "Sauberer Start",
    "Desktop shortcut": "Desktop-Verknüpfung",
    "Launch options": "Startoptionen",
    "Turn all features on": "Alle Funktionen aktivieren",
    "All features on": "Alle Funktionen aktiviert",
    "Settings saved to config.json": "Einstellungen in config.json gespeichert",
})

_TRANSLATIONS.update({
    "Last installed/updated:": "마지막 설치/업데이트:",
    "Start E-Sys or BimmerCode Backup Editor": "E-Sys 또는 BimmerCode 백업 편집기 실행",
    "E-Sys folder": "E-Sys 폴더",
    "psdzdata folder": "psdzdata 폴더",
    "Reference vehicle": "참조 차량",
    "Last installed/updated:": "마지막 설치/업데이트:",
    "src": "원본",
    "diag": "진단",
    "ecu": "ECU",
    "cafd": "CAFD",
    "date": "날짜",
    "Search": "검색",
    "Group": "그룹",
    "Import": "가져오기",
    "Refresh": "새로 고침",
    "Open out folder": "결과 폴더 열기",
    "Check originals": "원본 검사",
    "Backups (ctrl-click two for Diff)": "백업 (Ctrl 키를 누르고 두 개를 선택해 비교)",
    "Select a backup on the left.": "왼쪽에서 백업을 선택하세요.",
    "Stage selected value": "선택한 값 적용 예약",
    "Stage custom": "사용자 값 예약",
    "Write new backup": "새 백업 저장",
    "New backup written": "새 백업 저장 완료",
    "Nothing to write": "저장할 내용이 없습니다",
    "Write failed": "저장 실패",
    "Discard": "취소",
    "folder": "폴더",
    "status": "상태"
})


# Launcher window texts for every UI language (ocm/i18n_launcher.py). An entry already above wins.
_LOCALE_FRAGMENTS = {}
_PATTERNS = {}


def _merge_launcher_texts():
    import i18n_launcher as L
    for row in L.TABLE:
        en, texts = row[0], row[1:]
        for lang, text in zip(L.LANGS, texts):
            table = _TRANSLATIONS if lang == "ko" else _LOCALE_TRANSLATIONS.setdefault(lang, {})
            table.setdefault(en, text)
    for rx, texts in L.PATTERNS:
        compiled = re.compile(rx)
        for lang, text in zip(L.LANGS, texts):
            _PATTERNS.setdefault(lang, []).append((compiled, text))
    for en, texts in L.FRAGMENTS:
        for lang, text in zip(L.LANGS, texts):
            _LOCALE_FRAGMENTS.setdefault(lang, []).append((en, text))


_merge_launcher_texts()
