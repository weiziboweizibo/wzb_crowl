#!/bin/bash
echo "=== sentence_transformers installed? ==="
/root/pet_ai_backend/venv/bin/python -c "import sentence_transformers; print('OK', sentence_transformers.__version__)" 2>&1 | head -5
echo "=== chromadb installed? ==="
/root/pet_ai_backend/venv/bin/python -c "import chromadb; print('OK', chromadb.__version__)" 2>&1 | head -5
echo "=== test embedding load ==="
/root/pet_ai_backend/venv/bin/python -c "
import sys
sys.path.insert(0, '/root/pet_ai_backend')
import os
os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'
os.environ['HF_HUB_DISABLE_TELEMETRY'] = '1'
try:
    from sentence_transformers import SentenceTransformer
    print('trying local load...')
    # 检查本地是否有模型
    local_dir = '/root/pet_ai_backend/data/embedding_model'
    if os.path.exists(local_dir) and os.listdir(local_dir):
        print(f'local dir has files: {os.listdir(local_dir)}')
        model = SentenceTransformer(local_dir, device='cpu', trust_remote_code=True)
    else:
        print('local dir empty, trying online download BAAI/bge-m3...')
        model = SentenceTransformer('BAAI/bge-m3', device='cpu', trust_remote_code=True)
    dim = model.get_sentence_embedding_dimension()
    print(f'SUCCESS: dim={dim}')
    emb = model.encode('test', normalize_embeddings=True)
    print(f'encode OK, shape={emb.shape}')
except Exception as e:
    print(f'FAILED: {type(e).__name__}: {e}')
" 2>&1 | tail -20
echo "=== memory db dir ==="
ls -la /root/pet_ai_backend/data/memory_db/ 2>/dev/null | head -5
