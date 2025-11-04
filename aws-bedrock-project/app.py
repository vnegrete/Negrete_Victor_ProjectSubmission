import streamlit as st
import boto3
from botocore.exceptions import ClientError
import json
from bedrock_utils import query_knowledge_base, generate_response, valid_prompt


# Streamlit UI
st.title("Bedrock Chat Application")

# Sidebar for configurations
st.sidebar.header("Configuration")
model_id = st.sidebar.selectbox("Select LLM Model", ["anthropic.claude-3-haiku-20240307-v1:0", "anthropic.claude-3-5-sonnet-20240620-v1:0"])
kb_id = st.sidebar.text_input("Knowledge Base ID", "GLJ4YNNXLK")
temperature = st.sidebar.select_slider("Temperature", [i/10 for i in range(0,11)],1)
top_p = st.sidebar.select_slider("Top_P", [i/1000 for i in range(0,1001)], 1)

# Initialize chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display chat messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Chat input
if prompt := st.chat_input("What would you like to know?"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    if valid_prompt(prompt, model_id):
        # Query Knowledge Base
        kb_results = query_knowledge_base(prompt, kb_id)
        
        # Prepare context from Knowledge Base results
        context = "\n".join([result['content']['text'] for result in kb_results])
        
        # Generate response using LLM
        full_prompt = f"Context: {context}\n\nUser: {prompt}\n\n"
        response = generate_response(full_prompt, model_id, temperature, top_p)
        
        # Extract source documents
        sources = []
        for result in kb_results:
            if 'location' in result and 's3Location' in result['location']:
                source_uri = result['location']['s3Location']['uri']
                score = result.get('score', 0)
                sources.append(f"**Source:** {source_uri.split('/')[-1]} (Relevance: {score:.2f})")
        
        # Combine response with sources
        if sources:
            response_with_sources = f"{response}\n\n---\n\n**Sources:**\n\n" + "\n\n".join(sources)
        else:
            response_with_sources = response
    else:
        response_with_sources = "I'm unable to answer this, please try again"
    
    # Display assistant response
    with st.chat_message("assistant"):
        st.markdown(response_with_sources)
        st.session_state.messages.append({"role": "assistant", "content": response_with_sources})