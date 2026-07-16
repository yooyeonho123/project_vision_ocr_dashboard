import os
import csv
from pathlib import Path

def main():
    gt_path = Path("data/source_structured/ground_truth_multimodal_240.csv")
    report_path = Path("reports/data_image_validation_report.txt")
    
    # 보고서 폴더 확보
    report_path.parent.mkdir(parents=True, exist_ok=True)
    
    print("CSV 기반 이미지 검증을 시작합니다...")
    
    if not gt_path.exists():
        error_msg = f"에러: Ground Truth 파일을 찾을 수 없습니다: {gt_path}"
        print(error_msg)
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(error_msg + "\n")
        return

    # 변수 초기화
    records_count = 0
    record_ids = []
    duplicate_ids = []
    missing_images = []
    invalid_extensions = []
    
    try:
        # UTF-8 BOM(sig) 지원을 위해 utf-8-sig 사용
        with open(gt_path, mode="r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            
            for idx, row in enumerate(reader, start=1):
                # 빈 줄 건너뛰기
                if not row or not any(row.values()):
                    continue
                
                records_count += 1
                rec_id = row.get("record_id", "").strip()
                img_path_str = row.get("image_filename", "").strip()
                
                # 1. record_id 중복 체크
                if not rec_id:
                    rec_id = f"ROW_EMPTY_ID_{idx}"
                    
                if rec_id in record_ids:
                    duplicate_ids.append((idx, rec_id))
                else:
                    record_ids.append(rec_id)
                
                # 2. 이미지 파일 존재 여부 및 확장자 체크
                if img_path_str:
                    img_path = Path(img_path_str)
                    
                    # 확장자 검증 (.jpg, .jpeg 대소문자 무관)
                    ext = img_path.suffix.lower()
                    if ext not in ['.jpg', '.jpeg']:
                        invalid_extensions.append((rec_id, img_path_str, ext))
                    
                    # 파일 존재 여부 검증
                    if not img_path.exists():
                        missing_images.append((rec_id, img_path_str))
                else:
                    missing_images.append((rec_id, "경로명 없음"))
                    
    except Exception as e:
        error_msg = f"에러: CSV 파일을 읽는 동안 예외가 발생했습니다: {e}"
        print(error_msg)
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(error_msg + "\n")
        return

    # 보고서 텍스트 생성
    report_lines = []
    report_lines.append("==========================================================")
    report_lines.append("        [Project 2] OCR 데이터-이미지 무결성 검증 리포트")
    report_lines.append("==========================================================")
    report_lines.append(f"분석 일시: 2026-07-16 (로컬타임 기준)")
    report_lines.append(f"대상 파일: {gt_path}")
    report_lines.append(f"총 유효 CSV 레코드 수: {records_count} 건")
    report_lines.append("----------------------------------------------------------")
    report_lines.append("")
    
    # 요약 정보
    report_lines.append("[1] 무결성 검사 요약")
    report_lines.append(f"  - 중복된 record_id 수  : {len(duplicate_ids)} 건")
    report_lines.append(f"  - 실제 누락된 이미지 수: {len(missing_images)} 건")
    report_lines.append(f"  - 잘못된 확장자 이미지 수: {len(invalid_extensions)} 건")
    report_lines.append("")
    
    # 중복 record_id 명세
    report_lines.append("[2] 중복 record_id 목록")
    if duplicate_ids:
        report_lines.append("  | 행 번호 | 중복된 record_id |")
        report_lines.append("  |---------|------------------|")
        for row_num, d_id in duplicate_ids:
            report_lines.append(f"  | {row_num:^7} | {d_id:<16} |")
    else:
        report_lines.append("  ✔ 발견된 중복 record_id가 없습니다. (정상)")
    report_lines.append("")
    
    # 누락 이미지 명세
    report_lines.append("[3] 누락 이미지 목록")
    if missing_images:
        report_lines.append("  | record_id | 명시된 이미지 파일 경로 |")
        report_lines.append("  |-----------|--------------------------|")
        for r_id, p_str in missing_images:
            report_lines.append(f"  | {r_id:<9} | {p_str:<26} |")
    else:
        report_lines.append("  ✔ 누락된 이미지 파일이 존재하지 않습니다. (정상)")
    report_lines.append("")
    
    # 잘못된 확장자 명세
    report_lines.append("[4] 잘못된 확장자 파일 목록")
    if invalid_extensions:
        report_lines.append("  | record_id | 파일 경로 | 발견된 확장자 |")
        report_lines.append("  |-----------|-----------|---------------|")
        for r_id, p_str, ext in invalid_extensions:
            report_lines.append(f"  | {r_id:<9} | {p_str:<9} | {ext:^13} |")
    else:
        report_lines.append("  ✔ 잘못된 확장자(.jpg, .jpeg 외)를 가진 파일이 없습니다. (정상)")
    report_lines.append("")
    
    report_lines.append("==========================================================")
    report_lines.append("                         검증 종료")
    report_lines.append("==========================================================")
    
    # 보고서 저장
    try:
        with open(report_path, "w", encoding="utf-8") as rf:
            rf.write("\n".join(report_lines))
        print(f"검증 리포트가 정상적으로 저장되었습니다: {report_path}")
    except Exception as e:
        print(f"에러: 검증 리포트 저장 실패: {e}")
        
if __name__ == "__main__":
    main()
