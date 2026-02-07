import hashlib
import json
from time import time
from flask import Flask, jsonify, request

class iln_Blockchain:
    def __init__(self):
        self.iln_chain = []
        self.iln_mempool = []
        self.iln_balances = {}
        
        # Індивідуальні параметри згідно варіанту [Ilnytska, 27.08.1989]
        self.iln_SN = "Ilnytska"           # [SN]
        self.iln_start_nonce = 2708        # [DDMM]
        self.iln_target_suffix = "08"      # [MM]
        self.iln_max_nonce = 81989         # [MMYYYY] (081989)
        self.iln_initial_reward = 1989     # [YYYY]
        self.iln_reduction_factor = 8 + 1  # [MM] + 1 = 9
        
        # 1.2: Генезис-блок із попереднім хешем = SN
        print(">>> Ініціалізація Генезис-блоку...")
        self.iln_mine_block(iln_prev_hash=self.iln_SN)

    def iln_calculate_hash(self, iln_block):
        # Перетворюємо словник у JSON-рядок для хешування
        iln_block_string = json.dumps(iln_block, sort_keys=True).encode()
        return hashlib.sha256(iln_block_string).hexdigest()

    def iln_get_reward(self):
        # 2.2: Винагорода зменшується в (MM+1) разів кожні 2 блоки
        iln_halvings = len(self.iln_chain) // 2
        return self.iln_initial_reward / (self.iln_reduction_factor ** iln_halvings)

    def iln_mine_block(self, iln_prev_hash=None):
        if not iln_prev_hash:
            iln_prev_hash = self.iln_chain[-1]['iln_curr_hash']
        
        # 2.1: Coinbase-транзакція (винагорода майнеру)
        iln_reward = self.iln_get_reward()
        iln_coinbase_tx = {
            'iln_sender': "Coinbase",
            'iln_recipient': "Miner_Ilnytska",
            'iln_amount': iln_reward
        }
        # Додаємо винагороду на початок списку транзакцій
        current_transactions = [iln_coinbase_tx] + self.iln_mempool

        iln_nonce = self.iln_start_nonce
        iln_iterations = 0
        
        # 1.3 & 1.4: PoW (Лінійно-зростаючий перебір, бо "Ilnytska" - 8 літер)
        while True:
            iln_block_template = {
                'iln_index': len(self.iln_chain) + 1,
                'iln_timestamp': time(),
                'iln_transactions': current_transactions,
                'iln_nonce': iln_nonce,
                'iln_prev_hash': iln_prev_hash
            }
            iln_hash = self.iln_calculate_hash(iln_block_template)
            
            if iln_hash.endswith(self.iln_target_suffix):
                iln_block_template['iln_curr_hash'] = iln_hash
                iln_block_template['iln_iterations'] = iln_iterations
                self.iln_chain.append(iln_block_template)
                self.iln_update_balances(current_transactions)
                self.iln_mempool = [] # Очищуємо мемпул
                return iln_block_template
            
            iln_nonce += 1
            iln_iterations += 1
            if iln_nonce > self.iln_max_nonce:
                iln_nonce = self.iln_start_nonce

    def iln_update_balances(self, iln_transactions):
        for tx in iln_transactions:
            rec = tx['iln_recipient']
            sen = tx['iln_sender']
            amt = tx['iln_amount']
            self.iln_balances[rec] = self.iln_balances.get(rec, 0) + amt
            if sen != "Coinbase":
                self.iln_balances[sen] = self.iln_balances.get(sen, 0) - amt

# --- Налаштування Flask API ---
app = Flask(__name__)
iln_blockchain = iln_Blockchain()

@app.route('/chain', methods=['GET'])
def iln_full_chain():
    return jsonify({
        'chain': iln_blockchain.iln_chain,
        'length': len(iln_blockchain.iln_chain)
    }), 200

@app.route('/mine', methods=['GET'])
def iln_mine():
    iln_block = iln_blockchain.iln_mine_block()
    return jsonify({
        'message': "Новий блок намайнено успішно",
        'block': iln_block
    }), 200

@app.route('/transactions/new', methods=['POST'])
def iln_new_transaction():
    values = request.get_json()
    required = ['iln_sender', 'iln_recipient', 'iln_amount']
    if not all(k in values for k in required):
        return 'Відсутні дані для транзакції', 400
    
    iln_blockchain.iln_mempool.append(values)
    return jsonify({'message': f'Транзакцію додано до мемпулу'}), 201

@app.route('/balances', methods=['GET'])
def iln_get_balances():
    return jsonify({
        'balances': iln_blockchain.iln_balances,
        'mempool_size': len(iln_blockchain.iln_mempool)
    }), 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
    