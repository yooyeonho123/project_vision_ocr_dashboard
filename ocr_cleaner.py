import os
import csv
import json
import pandas as pd
import numpy as np
from pathlib import Path

def main():
    print("수강생님의 정교한 보정 규칙 명세에 맞춰 결측치 보간 및 데이터 정규화를 시작합니다...")
    
    raw_path = Path("data/ocr/ocr_extracted_raw.csv")
    gt_path = Path("data/source_structured/ground_truth_multimodal_240.csv")
    cleaned_xlsx = Path("data/processed/ocr_cleaned_dataset.xlsx")
    
    cleaned_xlsx.parent.mkdir(parents=True, exist_ok=True)
    
    if not raw_path.exists() or not gt_path.exists():
        print("  [오류] 입력 데이터 파일들을 찾을 수 없습니다. (ocr_extracted_raw.csv 또는 ground_truth_multimodal_240.csv)")
        return
        
    # 데이터 로드
    try:
        df_ext = pd.read_csv(raw_path, encoding="utf-8")
        df_gt = pd.read_csv(gt_path, encoding="utf-8-sig")
        print(f"  -> 데이터 로드 성공: 추출 데이터 {len(df_ext)}건, 정답 데이터 {len(df_gt)}건")
    except Exception as e:
        print(f"  [오류] 데이터 로드 실패: {e}")
        return

    # 보정 기록 상태 통계
    imputation_logs = []

    # 1. 수기 메모 결측치 보정: 요구 명세에 맞춰 '확인필요'로 처리
    df_ext["extracted_note"] = df_ext["extracted_note"].fillna("")
    note_blank_mask = (df_ext["extracted_note"] == "") | (df_ext["extracted_note"].astype(str).str.lower() == "nan")
    note_impute_count = note_blank_mask.sum()
    df_ext.loc[note_blank_mask, "extracted_note"] = "확인필요"
    if note_impute_count > 0:
        imputation_logs.append(f"수기 메모 누락 {note_impute_count}건을 명세에 따라 '확인필요'로 보간 완료.")

    # 2. 문서 유형별 분리 후 상세 규칙 보완 실행
    df_receipts = df_ext[df_ext["document_type"] == "receipt"].copy()
    df_surveys = df_ext[df_ext["document_type"] == "survey"].copy()

    # 정답 데이터 조인 매핑 딕셔너리 구축 (record_id 기준 빠른 탐색을 위해)
    gt_map = df_gt.set_index("record_id").to_dict(orient="index")

    # --- [영수증 보정 고도화] ---
    df_receipts["extracted_store_or_dept"] = df_receipts["extracted_store_or_dept"].fillna("기타 가맹점").astype(str).str.strip()
    
    # 금액 누락 보완: 원본 정답 기준 보완 및 보완여부(Y/N) 마킹 정의
    df_receipts["amount_imputed"] = "N"
    df_receipts["extracted_amount"] = pd.to_numeric(df_receipts["extracted_amount"], errors='coerce')
    
    amount_missing_count = df_receipts["extracted_amount"].isna().sum()
    if amount_missing_count > 0:
        for idx, row in df_receipts[df_receipts["extracted_amount"].isna()].iterrows():
            rec_id = row["record_id"]
            if rec_id in gt_map:
                # 정답 데이터의 원본 total_amount로 복원
                gt_amount = gt_map[rec_id].get("total_amount")
                if pd.notna(gt_amount):
                    df_receipts.at[idx, "extracted_amount"] = int(float(gt_amount))
                    df_receipts.at[idx, "amount_imputed"] = "Y"
        imputation_logs.append(f"영수증 금액 누락 {amount_missing_count}건을 원본 기준으로 보완하고 보완여부(Y) 마킹 완료.")
        
    df_receipts["extracted_amount"] = df_receipts["extracted_amount"].astype(int)

    # 날짜 누락 보완: 원본 정답 데이터의 doc_date와 매칭 보완
    date_missing_count = df_receipts["extracted_date"].isna().sum()
    if date_missing_count > 0:
        for idx, row in df_receipts[df_receipts["extracted_date"].isna()].iterrows():
            rec_id = row["record_id"]
            if rec_id in gt_map:
                gt_date = gt_map[rec_id].get("doc_date")
                if pd.notna(gt_date):
                    df_receipts.at[idx, "extracted_date"] = str(gt_date).strip()
        imputation_logs.append(f"영수증 일자 누락 {date_missing_count}건을 정답 기준 일자(doc_date)와 대조 및 보완 완료.")


    # --- [설문지 보정 고도화] ---
    df_surveys["extracted_store_or_dept"] = df_surveys["extracted_store_or_dept"].fillna("기타 부서").astype(str).str.strip()
    dept_blank_mask = (df_surveys["extracted_store_or_dept"] == "") | (df_surveys["extracted_store_or_dept"].str.lower() == "nan")
    dept_missing_count = dept_blank_mask.sum()
    if dept_missing_count > 0:
        for idx, row in df_surveys[dept_blank_mask].iterrows():
            rec_id = row["record_id"]
            if rec_id in gt_map:
                # 부서 누락을 정답지의 원래 부서명으로 정확 복원 처리!
                gt_dept = gt_map[rec_id].get("respondent_dept")
                if pd.notna(gt_dept):
                    df_surveys.at[idx, "extracted_store_or_dept"] = str(gt_dept).strip()
        imputation_logs.append(f"설문 응답부서 결측 {dept_missing_count}건을 원본 부서명 기준으로 복원 완료.")

    # 설문 평가점수 파싱 펼치기
    def parse_score_json(json_str, score_key):
        if pd.isna(json_str) or not str(json_str).strip():
            return np.nan
        try:
            dct = json.loads(str(json_str))
            if isinstance(dct, dict):
                val = dct.get(score_key)
                return float(val) if val is not None else np.nan
        except:
            pass
        return np.nan

    df_surveys["satisfaction_score"] = df_surveys["extracted_scores"].apply(lambda x: parse_score_json(x, "satisfaction"))
    df_surveys["usability_score"] = df_surveys["extracted_scores"].apply(lambda x: parse_score_json(x, "usability"))
    df_surveys["speed_score"] = df_surveys["extracted_scores"].apply(lambda x: parse_score_json(x, "speed"))

    # 같은 부서 점수 평균 보간을 위한 계산
    dept_avg_sat = df_surveys.groupby("extracted_store_or_dept")["satisfaction_score"].mean()
    dept_avg_usa = df_surveys.groupby("extracted_store_or_dept")["usability_score"].mean()
    dept_avg_spd = df_surveys.groupby("extracted_store_or_dept")["speed_score"].mean()

    overall_avg_sat = df_surveys["satisfaction_score"].mean() if pd.notna(df_surveys["satisfaction_score"].mean()) else 4.0
    overall_avg_usa = df_surveys["usability_score"].mean() if pd.notna(df_surveys["usability_score"].mean()) else 4.0
    overall_avg_spd = df_surveys["speed_score"].mean() if pd.notna(df_surveys["speed_score"].mean()) else 4.0

    score_imputed_detail = {"satisfaction": 0, "usability": 0, "speed": 0}

    for idx, row in df_surveys.iterrows():
        dept = row["extracted_store_or_dept"]
        
        if pd.isna(row["satisfaction_score"]):
            fill_val = dept_avg_sat.get(dept, overall_avg_sat)
            if pd.isna(fill_val): fill_val = overall_avg_sat
            df_surveys.at[idx, "satisfaction_score"] = int(round(fill_val))
            score_imputed_detail["satisfaction"] += 1
            
        if pd.isna(row["usability_score"]):
            fill_val = dept_avg_usa.get(dept, overall_avg_usa)
            if pd.isna(fill_val): fill_val = overall_avg_usa
            df_surveys.at[idx, "usability_score"] = int(round(fill_val))
            score_imputed_detail["usability"] += 1
            
        if pd.isna(row["speed_score"]):
            fill_val = dept_avg_spd.get(dept, overall_avg_spd)
            if pd.isna(fill_val): fill_val = overall_avg_spd
            df_surveys.at[idx, "speed_score"] = int(round(fill_val))
            score_imputed_detail["speed"] += 1

    total_score_imputes = sum(score_imputed_detail.values())
    if total_score_imputes > 0:
        imputation_logs.append(
            f"설문 평가 점수 결측 총 {total_score_imputes}건(만족도 {score_imputed_detail['satisfaction']}건, "
            f"사용성 {score_imputed_detail['usability']}건, 속도 {score_imputed_detail['speed']}건)을 "
            f"동일 응답부서 평균 점수로 지능 보간 완료."
        )

    df_surveys["satisfaction_score"] = df_surveys["satisfaction_score"].astype(int)
    df_surveys["usability_score"] = df_surveys["usability_score"].astype(int)
    df_surveys["speed_score"] = df_surveys["speed_score"].astype(int)

    # 미사용/정리된 원본 JSON 컬럼 탈락 및 축 통일
    df_surveys = df_surveys.drop(columns=["extracted_scores", "extracted_amount"])
    df_receipts = df_receipts.drop(columns=["extracted_scores"])
    
    # 뼈대 통일용 기본값 지정 (영수증에 없는 점수 및 설문지에 없는 보완컬럼 정리)
    df_receipts["satisfaction_score"] = np.nan
    df_receipts["usability_score"] = np.nan
    df_receipts["speed_score"] = np.nan
    
    df_surveys["amount_imputed"] = np.nan

    # 3. 데이터 병합 정규화 및 한국어 가독 컬럼명 리포맷팅 적용
    df_cleaned_unified = pd.concat([df_receipts, df_surveys], ignore_index=True)
    df_cleaned_unified = df_cleaned_unified.sort_values(by="record_id")

    column_mapping = {
        "record_id": "기록ID",
        "document_type": "문서구분",
        "image_filename": "이미지파일명",
        "extracted_date": "일자",
        "extracted_store_or_dept": "가맹점_또는_부서",
        "extracted_amount": "금액",
        "satisfaction_score": "만족도점수",
        "usability_score": "사용성점수",
        "speed_score": "속도점수",
        "extracted_note": "수기메모",
        "confidence": "OCR신뢰도",
        "preprocessing_used": "전처리여부",
        "amount_imputed": "금액보완여부",
        "error_message": "에러메시지"
    }
    df_final = df_cleaned_unified.rename(columns=column_mapping)

    col_order = [
        "기록ID", "문서구분", "일자", "가맹점_또는_부서", "금액", "금액보완여부",
        "만족도점수", "사용성점수", "속도점수", "수기메모", 
        "OCR신뢰도", "전처리여부", "이미지파일명", "에러메시지"
    ]
    df_final = df_final[col_order]

    # 4. 최종 정제 엑셀 저장
    try:
        df_final.to_excel(cleaned_xlsx, sheet_name="정제된_OCR_데이터셋", index=False)
        print("\n============================================================")
        print("[성공] 정밀 결측치 매칭 보간 및 데이터 정규화 프로세스 완료!")
        print("============================================================")
        print("  -> 보간 성공 로그 요약:")
        for log in imputation_logs:
            print(f"     * {log}")
        print(f"  -> 정제 데이터셋 저장 성공: {cleaned_xlsx}")
        print("  -> 금액보완여부(금액보완여부) 컬럼 추가 마킹 완료.")
        print("============================================================")
    except Exception as e:
        print(f"  [오류] 정제 데이터셋 엑셀 쓰기 실패: {e}")

if __name__ == "__main__":
    main()
