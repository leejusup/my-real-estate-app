import streamlit as st
import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import re
from adjustText import adjust_text

# ==========================================
# [설정] 한글 폰트 및 페이지 세팅
# ==========================================
font_path = '/usr/share/fonts/truetype/nanum/NanumGothic.ttf'
font_name = fm.FontProperties(fname=font_path).get_name()
plt.rcParams['font.family'] = font_name
plt.rcParams['axes.unicode_minus'] = False

# 스마트폰 화면에 맞게 웹페이지 기본 설정
st.set_page_config(page_title="내 손안의 부동산", page_icon="🏢", layout="centered")

DB_NAME = "real_estate_data.db"

def clean_price(price_str):
    if not isinstance(price_str, str) or '매매' not in price_str: return None 
    num_str = re.sub(r'[^0-9억]', '', price_str)
    if '억' in num_str:
        parts = num_str.split('억')
        eok = int(parts[0]) if parts[0] else 0
        man = int(parts[1]) if len(parts) > 1 and parts[1] else 0
        return eok * 10000 + man
    return int(num_str) if num_str else None

# DB에서 데이터를 불러와 캐싱(속도 향상)
@st.cache_data
def load_data():
    try:
        conn = sqlite3.connect(DB_NAME)
        df = pd.read_sql("SELECT * FROM apt_list", conn)
        conn.close()
        
        if df.empty: return pd.DataFrame()
        
        df['price_num'] = df['price'].apply(clean_price)
        df = df.dropna(subset=['price_num'])
        df['crawl_time'] = pd.to_datetime(df['crawl_time'])
        df['price_eok'] = df['price_num'] / 10000
        return df
    except Exception as e:
        st.error(f"DB 읽기 에러: {e}")
        return pd.DataFrame()

# ==========================================
# 📱 앱 화면 UI 구성 시작
# ==========================================
st.title("🏢 내 손안의 부동산 대시보드")
st.markdown("언제 어디서든 관심 단지의 시세 흐름을 스마트폰으로 확인하세요!")

df = load_data()

if df.empty:
    st.warning("데이터베이스에 수집된 매물 데이터가 없습니다. 먼저 크롤러를 실행해 주세요!")
else:
    apt_list = sorted(df['apt_name'].unique())
    
    # 터치하기 편한 다중 선택(Multi-select) 위젯!
    selected_apts = st.multiselect(
        "📊 분석할 아파트 단지를 선택하세요 (여러 개 선택 가능):", 
        options=apt_list, 
        default=apt_list[:1] if len(apt_list) > 0 else [] # 기본으로 1개 선택해두기
    )
    
    if st.button("📈 시세 그래프 그리기", use_container_width=True):
        if not selected_apts:
            st.error("단지를 최소 1개 이상 선택해 주세요.")
        else:
            with st.spinner("그래프를 생성하고 있습니다..."):
                target_df = df[df['apt_name'].isin(selected_apts)].copy()
                
                # 모바일에 최적화된 그래프 크기
                fig, ax = plt.subplots(figsize=(10, 6))
                texts = []
                
                for apt in selected_apts:
                    apt_data = target_df[target_df['apt_name'] == apt].groupby('crawl_time')['price_eok'].mean()
                    ax.plot(apt_data.index, apt_data.values, marker='o', linewidth=2.5, label=apt)
                    
                    for x, y in zip(apt_data.index, apt_data.values):
                        texts.append(ax.text(x, y, f'{apt} {y:.1f}억', fontsize=9, fontweight='bold', color='#444444'))
                
                ax.set_title('선택 단지 매매가 흐름 분석', fontsize=14, fontweight='bold', pad=15)
                ax.set_xlabel('수집 시간', fontsize=11)
                ax.set_ylabel('평균 호가 (단위: 억)', fontsize=11)
                ax.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
                ax.grid(True, linestyle='--', alpha=0.7)
                plt.xticks(rotation=45)
                
                # 글씨 겹침 방지
                adjust_text(texts, arrowprops=dict(arrowstyle="-", color='gray', lw=0.5), ax=ax)
                fig.tight_layout()
                
                # 만들어진 그래프를 웹(앱) 화면에 띄우기
                st.pyplot(fig)
                st.success("✅ 차트 생성 완료!")
