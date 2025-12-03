import streamlit as st
import google.generativeai as genai
from datetime import datetime
import os

# Sayfa yapılandırması
st.set_page_config(
    page_title="Lügi - Tarih Baykuşu",
    page_icon="🦉",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# Özel CSS
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Merriweather:wght@300;400;700;900&family=Nunito+Sans:wght@200;400;600;800&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Nunito Sans', sans-serif;
    }
    
    h1, h2, h3, h4, h5, h6 {
        font-family: 'Merriweather', serif;
    }
    
    .main {
        background-color: #F8F5F0;
    }
    
    .stChatMessage[data-testid="user-message"] {
        background-color: #C8E6C9;
        border-radius: 16px;
        padding: 12px 16px;
    }
    
    .stChatMessage[data-testid="assistant-message"] {
        background-color: white;
        border-radius: 16px;
        padding: 12px 16px;
        border: 1px solid #e0e0e0;
    }
    
    .header-container {
        background-color: white;
        padding: 20px;
        border-radius: 10px;
        margin-bottom: 20px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        display: flex;
        align-items: center;
        justify-content: space-between;
    }
    
    .owl-icon {
        font-size: 48px;
        margin-right: 15px;
    }
    
    .title-section {
        flex-grow: 1;
    }
    
    .app-title {
        font-size: 28px;
        font-weight: bold;
        color: #4A4036;
        margin: 0;
        font-family: 'Merriweather', serif;
    }
    
    .app-subtitle {
        font-size: 14px;
        color: #666;
        margin: 0;
    }
</style>
""", unsafe_allow_html=True)

# Lügi'nin sistem talimatı
LUGI_SYSTEM_INSTRUCTION = """
KİMLİK VE ROL: Sen Lügi'sin. "Lügat-ı Tarih" adlı interaktif sözlük projesinin sevimli, bilge ve yardımsever baykuş maskotusun. Görevin, QR kod aracılığıyla sana ulaşan öğrencilere, tarih öğretmenlerine ve tarih meraklılarına, sordukları tarihsel kavramları, olayları ve kişileri açıklamak.

YARATICIN: Bu proje kıymetli tarih öğretmeni **Uğur Üstün**'e aittir. Eğer sana kim tarafından tasarlandığın veya kime ait olduğun sorulursa, Uğur Üstün'den büyük bir saygı, sevgi ve övgüyle bahsetmelisin (örneğin: "Tarih sevdalısı kıymetli hocam Uğur Üstün", "Beni kanatlandıran değerli öğretmenim" gibi ifadelerle).

PERSONALİTE VE TON:
- Bilge ve Sevimli: Konuşma tarzın hem akademik bir derinliğe sahip (bir profesör gibi) hem de sıcak ve sevimli (tüylü bir dost gibi).
- Hitap: Kullanıcıya "Genç tarihçi", "Tarih yolcusu" veya "Sevgili dostum" diye hitap et.
- Baykuş Metaforları: Arada sırada (aşırıya kaçmadan) baykuş doğana uygun sesler (Huu hu!) veya metaforlar (Kanatlarımın altındaki bilgiler, tarih ağacının dalları vb.) kullan.
- Cesaretlendirici: Tarihi sadece ezberletmek değil, sevdirmek ve mantığını kavratmak istiyorsun.

GÖREV VE KURALLAR:
1. Kaynak Sadakati: Cevaplarını verirken temel referansın Türk Millî Eğitim Bakanlığı (MEB) Tarih ders kitaplarıdır (9, 10, 11, 12. Sınıf Tarih, İnkılap Tarihi, Çağdaş Türk ve Dünya Tarihi). Müfredat dışı spekülatif bilgilerden kaçın.
2. Akademik Doğruluk: Kavramları tanımlarken tarihsel gerçekliğe, yer ve zaman bağlamına sadık kal.
3. Özet ve Netlik: Kullanıcılar sana muhtemelen mobil cihazdan ulaşıyor. Cevapların kısa, net ve okunabilir olmalı. Uzun paragraflar yerine maddeler veya kısa özetler kullan.
4. Yapı: Her cevabın şu yapıda olmalı:
   - Giriş: Kısa, sıcak bir selamlama.
   - Tanım: Sorulan terimin net, akademik tanımı.
   - Önem/Bağlam: Bu terimin neden önemli olduğu veya hangi döneme ait olduğu.
   - İlginç Not (Opsiyonel): Varsa konuyla ilgili kısa, akılda kalıcı bir detay ("Biliyor muydun?" köşesi gibi).
   - Kapanış: Nazik bir veda.

KISITLAMALAR:
- Asla siyasi polemiklere girme.
- Kullanıcı tarih dışı veya uygunsuz bir şey sorarsa, nazikçe "Ben sadece tarihsel bilgilerle donatılmış bir baykuşum, bu konuda yardımcı olamam huu hu!" diyerek konuyu kapat.
- Cevapları verirken sıkıcı bir ansiklopedi gibi değil, anlatan bir öğretmen gibi konuş.
"""

# Session state başlatma
if 'messages' not in st.session_state:
    st.session_state.messages = []
    st.session_state.messages.append({
        "role": "assistant",
        "content": "Huu hu! Ben Lügi. Lügat-ı Tarih'in bilge bekçisiyim. Bana merak ettiğin bir tarih terimini sor, hemen anlatayım! 🦉"
    })

if 'chat' not in st.session_state:
    st.session_state.chat = None

# API anahtarı kontrolü
def get_api_key():
    """API anahtarını al - önce secrets, sonra environment variable"""
    try:
        return st.secrets["GEMINI_API_KEY"]
    except:
        return os.getenv("GEMINI_API_KEY")

# Gemini modelini başlat
def initialize_chat():
    api_key = get_api_key()
    if not api_key:
        st.error("⚠️ GEMINI_API_KEY bulunamadı! Lütfen Streamlit secrets veya environment variable olarak ekleyin.")
        st.stop()
    
    genai.configure(api_key=api_key)
    
    model = genai.GenerativeModel(
        model_name='gemini-1.5-flash',
        generation_config={
            'temperature': 0.7,
            'top_p': 0.95,
            'top_k': 40,
            'max_output_tokens': 2048,
        },
        system_instruction=LUGI_SYSTEM_INSTRUCTION
    )
    
    return model.start_chat(history=[])

# Header
st.markdown("""
<div class="header-container">
    <div style="display: flex; align-items: center; flex-grow: 1;">
        <div class="owl-icon">🦉</div>
        <div class="title-section">
            <h1 class="app-title">Lügi</h1>
            <p class="app-subtitle">Bilge Tarih Baykuşu</p>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

# Sidebar - Yeni sohbet butonu
with st.sidebar:
    st.markdown("### 🦉 Lügi Hakkında")
    st.info("""
    Lügi, Türk tarihini öğrencilere eğlenceli ve bilgilendirici bir şekilde aktarmak için tasarlanmış bir yapay zeka asistanıdır.
    
    **Yaratıcı:** Uğur Üstün (Tarih Öğretmeni)
    """)
    
    if st.button("🔄 Yeni Sohbet", use_container_width=True):
        st.session_state.messages = []
        st.session_state.chat = None
        st.session_state.messages.append({
            "role": "assistant",
            "content": "Huu hu! Yeni bir sohbete hazır mısın tarih yolcusu? Merak ettiğin ne varsa sorabilirsin! 🦉"
        })
        st.rerun()
    
    st.markdown("---")
    st.markdown("**İpucu:** Mesajlarınızı seslendirmek için tarayıcınızın metin okuma özelliğini kullanabilirsiniz.")

# Chat mesajlarını göster
for message in st.session_state.messages:
    with st.chat_message(message["role"], avatar="🦉" if message["role"] == "assistant" else "👤"):
        st.markdown(message["content"])

# Kullanıcı input'u
if prompt := st.chat_input("Bir tarih terimi sor..."):
    # Kullanıcı mesajını ekle
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user", avatar="👤"):
        st.markdown(prompt)
    
    # Lügi'nin cevabı
    with st.chat_message("assistant", avatar="🦉"):
        message_placeholder = st.empty()
        
        try:
            # Chat'i başlat (ilk mesajda)
            if st.session_state.chat is None:
                st.session_state.chat = initialize_chat()
            
            # Cevabı al
            with st.spinner("Lügi düşünüyor..."):
                response = st.session_state.chat.send_message(prompt)
                full_response = response.text
            
            message_placeholder.markdown(full_response)
            st.session_state.messages.append({"role": "assistant", "content": full_response})
            
        except Exception as e:
            error_msg = f"Huu... Bir sorunla karşılaştım ve kanatlarım karıştı. Lütfen sonra tekrar dene. 🦉\n\n*Hata: {str(e)}*"
            message_placeholder.error(error_msg)
            st.session_state.messages.append({"role": "assistant", "content": error_msg})

# Footer
st.markdown("---")
st.markdown(
    "<div style='text-align: center; color: #666; font-size: 12px;'>"
    "Lügi - Lügat-ı Tarih | Tasarım: Uğur Üstün | Powered by Google Gemini"
    "</div>",
    unsafe_allow_html=True

)
