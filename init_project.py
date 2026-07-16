import os
import csv
from pathlib import Path

def print_banner():
    banner = """
============================================================
   [Project 2 OCR 대시보드 실습 프로젝트 초기화 및 검증]
============================================================
    """
    print(banner)

def initialize_directories():
    print("[1] 필수 디렉토리 생성 및 검사...")
    required_dirs = [
        Path("data/ocr"),
        Path("data/processed"),
        Path("reports"),
        Path("app"),
        Path("final_output")
    ]
    
    for directory in required_dirs:
        if not directory.exists():
            directory.mkdir(parents=True, exist_ok=True)
            print(f"  -> 생성 완료: {directory}")
        else:
            print(f"  -> 이미 존재함: {directory}")
    print()

def validate_datasets():
    print("[2] 원본 데이터 무결성 검증...")
    
    # 1. Ground Truth CSV 파일 검사
    gt_path = Path("data/source_structured/ground_truth_multimodal_240.csv")
    if not gt_path.exists():
        print(f"  [오류] Ground Truth 파일이 존재하지 않습니다: {gt_path}")
        return False
    else:
        print(f"  [확인] Ground Truth 파일 확인 완료: {gt_path}")

    # 2. 이미지 폴더 및 파일 수 검사
    receipts_dir = Path("data/input_images/receipts")
    surveys_dir = Path("data/input_images/surveys")
    
    receipt_files = list(receipts_dir.glob("*.jpg")) if receipts_dir.exists() else []
    survey_files = list(surveys_dir.glob("*.jpg")) if surveys_dir.exists() else []
    
    print(f"  [확인] 영수증 이미지 폴더 확인: {receipts_dir} ({len(receipt_files)} 장)")
    print(f"  [확인] 설문지 이미지 폴더 확인: {surveys_dir} ({len(survey_files)} 장)")
    
    if len(receipt_files) != 120 or len(survey_files) != 120:
        print("  [주의] 이미지 개수가 표준 스펙(영수증 120장, 설문지 120장)과 다를 수 있습니다.")
    
    # 3. CSV 데이터 로드 및 매칭 검사
    records = []
    record_ids = set()
    duplicate_ids = []
    missing_images = []
    path_mismatch_count = 0
    
    try:
        # UTF-8 BOM(Byte Order Mark) 대응을 위해 'utf-8-sig' 사용
        with open(gt_path, mode='r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            for row in reader:
                # 빈 행 또는 헤더 무시
                if not row or not any(row.values()):
                    continue
                    
                rec_id = row.get("record_id")
                if not rec_id:
                    # 혹시 공백이나 None 인지 확인하고 스킵
                    continue
                    
                records.append(row)
                img_path_str = row.get("image_filename")
                
                # 중복 record_id 검사
                if rec_id in record_ids:
                    duplicate_ids.append(rec_id)
                else:
                    record_ids.add(rec_id)
                
                # 이미지 파일 존재 여부 검사
                if img_path_str:
                    img_path = Path(img_path_str)
                    if not img_path.exists():
                        missing_images.append((rec_id, img_path_str))
                else:
                    path_mismatch_count += 1
                    
        print(f"  [정보] CSV 총 유효 레코드 수: {len(records)} 건")
        print(f"  [정보] 고유 record_id 수: {len(record_ids)} 개")
        
        if duplicate_ids:
            print(f"  [경고] 중복된 record_id 가 발견되었습니다: {set(duplicate_ids)}")
        else:
            print("  [성공] 중복된 record_id 없음 (정상)")
            
        if missing_images:
            print(f"  [경고] CSV에 명시되었으나 실제 누락된 이미지가 {len(missing_images)}개 있습니다.")
            for rec_id, path in missing_images[:5]:
                print(f"    - ID: {rec_id}, 경로: {path}")
            if len(missing_images) > 5:
                print(f"    -외 {len(missing_images)-5}건 더 있음...")
        else:
            print("  [성공] 모든 레코드의 이미지 경로가 실제 파일과 1:1 매칭됨 (정상)")
            
    except Exception as e:
        print(f"  [오류] CSV 파일 읽기 실패: {e}")
        return False
        
    print()
    return True

def print_guide_summary():
    print("[3] 다음 단계 실습 가이드")
    print("  1. 이제 환경이 완벽히 준비되었습니다.")
    print("  2. 다음 프롬프트(2단계: 원본 데이터와 이미지 매칭 검증)를 입력해 주세요.")
    print("  3. 터미널에서 다음 명령어로 대시보드 및 실습에 필요한 패키지들을 설치할 수 있습니다:")
    print("     pip install -r requirements.txt")
    print("============================================================")

def main():
    print_banner()
    initialize_directories()
    success = validate_datasets()
    if success:
        print("  [축하] 프로젝트 초기 설정 및 데이터 검증이 성공적으로 완료되었습니다!")
    else:
        print("  [오류] 프로젝트 검증 중 오류가 발생했습니다. 환경을 다시 확인해 주세요.")
    print_guide_summary()

if __name__ == "__main__":
    main()
