import streamlit as st
import matplotlib.pyplot as plt
import re
import requests
from bs4 import BeautifulSoup
from openai import OpenAI
import psycopg2

# font
plt.rc('font', family='Malgun Gothic')

BASE_PATH = '.'

st.set_page_config(page_title="KRXpert", page_icon=":star2:",
                   layout="wide", initial_sidebar_state="expanded",)

# title
st.title(':chart_with_upwards_trend: [KRXpert] KRX Regulations Chatbot - Demo')
st.markdown('---')

# sidebar
with st.sidebar:
    # width
    st.markdown(f'''
        <style>
            section[data-testid="stSidebar"] .css-ng1t4o {{width: 10rem;}}
            section[data-testid="stSidebar"] .css-1d391kg {{width: 10rem;}}
        </style>
    ''',unsafe_allow_html=True)

    # real-time KOSPI,KOSDAQ index crawling
    st.markdown("<br><br><br><br><br>", unsafe_allow_html=True)

    url = 'https://finance.naver.com/sise/index.naver?code=KOSPI'

    response = requests.get(url)
    soup = BeautifulSoup(response.content, 'html.parser')

    kospi_index = soup.find('span', id='KOSPI_now').text
    kospi_fluctuate = soup.find('span', id='KOSPI_change').text
    result_kospi = re.findall(r'[0-9.+-]+',kospi_fluctuate)
    kospi_updown = result_kospi[1][0]
    
    color = ''
    if kospi_updown == '+':
        color = 'red'
    elif kospi_updown == '-':
        color = 'blue'
  
    #st.markdown(f'### <center><strong>KOSPI \n <center>{kospi_index}</strong> &nbsp;&nbsp;&nbsp;&nbsp;&nbsp; <small><span style="color:{color}">{result_kospi[0]}</span></small> <small><span style="color:{color}">{result_kospi[1]}</span></small></center>',unsafe_allow_html= True)
    st.metric(label="KOSPI",value=f"{kospi_index}",delta=f"{result_kospi[0]}   {result_kospi[1]}(%)")

    kosdaq_index = soup.find('span', id='KOSDAQ_now').text
    kosdaq_fluctuate = soup.find('span', id='KOSDAQ_change').text
    result_kosdaq = re.findall(r'[0-9.+-]+',kosdaq_fluctuate)
    kosdaq_updown = result_kosdaq[1][0]
    
    color_kosdaq = ''
    if kosdaq_updown == '+':
        color_kosdaq = 'red'
    elif kosdaq_updown == '-':
        color_kosdaq= 'blue'

    #st.markdown(f'### <center><strong>KOSDAQ \n  <center>{kosdaq_index}</strong> &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;  <small><span style="color:{color_kosdaq}">{result_kosdaq[0]}</span></small> <span style="color:{color_kosdaq}">{result_kosdaq[1]}</span></small></center>', unsafe_allow_html= True)
    st.metric(label="KOSDAQ",value=f"{kosdaq_index}",delta=f"{result_kosdaq[0]}   {result_kosdaq[1]}(%)")

#################################################################################################################################

# chat about KOSPI market business regulations and corresponding enforcement regulations with KRXpert
query = st.chat_input("Message KRXpert...") # Default: None

# query example 1 : What is the quotation receiving hours?
# query example 2 : Is selling stocks to be acquired by the right exercise of convertible bonds considered as short sale?
# query example 3 : What is the member's obligation when receiving covered short sell order?
# query example 4 : What is the quotation limit for to-be-delisted stocks?
# query example 5 : Before transmitting quotations to the Exchange system, what does each member need to inspect?

# OpenAI API Key
client = OpenAI(api_key='')

# chat only when user's input is not None
if query is not None:
    # query2idx
    topK = 3 # the number of most relevant articles

    # set LLM type
    if "openai_model" not in st.session_state:
        st.session_state["openai_model"] = "gpt-3.5-turbo"

    # set message list(initialization)
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # if history of chat exists, show all the contents and specify who says each content
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # show current user's query & store after past chats
    with st.chat_message("user"):
        st.markdown(query)
        st.session_state.messages.append({"role": "user", "content": query})
    
    # import table of contents(KOSPI market business regulations) only
    with open('content.txt', 'r') as file:
        context = file.read()

    # at first, find the indices of target articles required to answer the user's query
    # based on the table of contents using OpenAI API
    response_idx = client.chat.completions.create(
            model=st.session_state["openai_model"],
            messages=[
                {"role": "system", "content": f"You are a helpful assistant designed to choose the top {topK} indices of articles required to answer the user's query based on the context document.\
                No other comments are allowed."},
                {"role": "user", "content": f"The context document is {context}. The user's query is {query}.\
                What are the indices of articles required to answer the user's query based on the context document?\
                Your answer must be in a list with {topK} strings of indices in the order of importance (e.g [92, 88, 102, ...])"},
            ],
            )
    parts = response_idx.choices[0].message.content.strip("[]").split(",")
    index_list = [part.strip() for part in parts]

    # DB connection & find target articles details
    conn = psycopg2.connect(
            database="postgres",
            host="localhost",
            port="5432"
    )

    cursor = conn.cursor()
    table_name = 'krxregulation'

    column_mapping = {
        'doc':'document type',
        'no':'regulation number',
        'title':'title of regulation',
        'body':'content of regulation',
    }
    dbquery1 = f"SELECT {', '.join(column_mapping.keys())} FROM {table_name} \
                 WHERE no IN ('{index_list[0]}','{index_list[1]}','{index_list[2]}') and doc = 'MB'"
    cursor.execute(dbquery1)
    results1 = cursor.fetchall()

    cursor.close()
    conn.close()

    # two-step strategy to get meaningful answers from KRXpert
    with st.chat_message("assistant"):
        message_placeholder = st.empty()
        ans = ""
        # step 1 : get answer based on target articles details of KOSPI market business regulations
        for response in client.chat.completions.create(
            model=st.session_state["openai_model"],
            messages=[
                {"role": "system", "content": f"You are a helpful assistant designed to find the answer for the question"},
                {"role": "user", "content": f"The source document is {results1}. The user's query is {query}.\
                What is the best answer on the user's query based on the source document? \
                Your answer must be with the numbers specified with § mark. \
                If enforcement rules need to answer the query, please mention enforcement rules. \
                If not, please do not mention about enforcement rules."},
            ],
            stream=True,
        ):
            ans += (response.choices[0].delta.content or "")
        # show KRXpert's answer based on target articles details
            message_placeholder.markdown(ans + "▌")
        message_placeholder.markdown(ans)
        
        # Additional explanation with relevant enforcement rules
        if 'Enforcement Rules' in ans:
            # DB connection & find target enforcement rules details
            conn = psycopg2.connect(
                    database="postgres",
                    host="localhost",
                    port="5432"
            )

            cursor = conn.cursor()
            table_name = 'krxregulation'

            column_mapping = {
                'doc':'document type',
                'no':'regulation number',
                'title':'title of regulation',
                'body':'content of regulation',
            }

            dbquery2 = f"SELECT {', '.join(column_mapping.keys())} FROM {table_name} \
                         WHERE doc = 'MB_ER' AND body similar to '%(§{index_list[0]}|§{index_list[1]}|§{index_list[2]})%' LIMIT 3"
            cursor.execute(dbquery2)
            results2 = cursor.fetchall()

            cursor.close()
            conn.close()

            ans += " "
            # step 2 : get answer based on target enforcement rules details of corresponding enforcement regulations
            for response_er in client.chat.completions.create(
                model=st.session_state["openai_model"],
                messages=[
                    {"role": "system", "content": f"You are a helpful assistant designed to find the answer for the question"},
                    {"role": "user", "content": f"{ans}. The user's query is {query}. \
                    Relevant Enforcement Rules document is {results2}. \
                    What is the best answer on the user's query based on the Enforcement Rule? \
                    Your answer must have reference number specified with § mark."},
                ],
                stream=True,
            ):
                ans += (response_er.choices[0].delta.content or "")

            # show KRXpert's additional answer based on target enforcement rules details
                message_placeholder.markdown(ans + "▌")
            message_placeholder.markdown(ans)
        # store entire answers after past chats
        st.session_state.messages.append({"role": "assistant", "content": ans})

