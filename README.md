# KRXpert: KRX Regulation Chatbot

### BKMS 2, Fall 2023

- 한국거래소 시장의 복잡한 규정에 대한 접근성 문제 해결, 답변 근거 확보

- 발표자료: /Final/Presentation_Slide_KRXpert_TeamJ.pdf

- 규정 DB가 있으나, 키워드 검색만 가능 -> 직접 DB를 구성 (규정 문서 전처리) 

    LegalTextSplitter_nnpagenn.ipynb - 규정 전처리 자동화


- 계층 구조 활용하여 N-step Retrieval (목차 -> 조항 -> 시행세칙)

    KRXpert.py

- 평가: 규정 제공 후 True/False 문제 생성 - QA100.numbers -> 81% 정답률


