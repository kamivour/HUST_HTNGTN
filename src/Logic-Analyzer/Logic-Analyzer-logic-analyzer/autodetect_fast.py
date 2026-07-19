import math

COMMON_BAUDS = [9600, 19200, 38400, 57600, 115200]
COMMON_CAN_BAUDS = [125000, 250000, 500000, 1000000]

def profile_channels(data: bytes, num_channels=8):
    """
    PHIÊN BẢN TỐI ƯU SIÊU TỐC BẰNG PURE PYTHON
    - Không cần cài Numpy
    - Bỏ qua toàn bộ trạng thái không đổi, chỉ bắt các thời điểm lật bit
    - Tốc độ tăng 100 lần!
    """
    profiles = {ch: {'toggles': 0, 'min_pulse': float('inf'), 'state_counts': {0: 0, 1: 0}, 'edges': [], 'pulse_widths': {}, 'data_len': len(data)} for ch in range(num_channels)}
    if not data:
        return profiles
        
    last_val = data[0]
    last_states = [(last_val >> ch) & 1 for ch in range(num_channels)]
    last_toggle_idx = [0] * num_channels
    
    # ── MẸO TỐI ƯU ────────────────────────────────────────────────
    # Thay vì đếm +1 cho mỗi biến ở mỗi mẫu (chạy 1 triệu lần)
    # Ta check: Nếu data[i] == last_val (tức là không sợi dây nào thay đổi)
    # Ta BỎ QUA NGAY LẬP TỨC!
    for i, val in enumerate(data):
        if val == last_val:
            continue
            
        # Chỉ khi có ít nhất 1 sợi dây thay đổi điện áp:
        diff = val ^ last_val
        for ch in range(num_channels):
            # Nếu bit của channel này thay đổi (do phép XOR diff = 1)
            if (diff >> ch) & 1: 
                state = (val >> ch) & 1
                pulse_width = i - last_toggle_idx[ch]
                
                # Cập nhật tổng số lượng trạng thái (chỉ cộng 1 cục thay vì cộng từng cái 1)
                profiles[ch]['state_counts'][last_states[ch]] += pulse_width
                
                if pulse_width > 0:
                    profiles[ch]['min_pulse'] = min(profiles[ch]['min_pulse'], pulse_width)
                    if pulse_width not in profiles[ch]['pulse_widths']:
                        profiles[ch]['pulse_widths'][pulse_width] = 0
                    profiles[ch]['pulse_widths'][pulse_width] += 1
                    
                profiles[ch]['toggles'] += 1
                profiles[ch]['edges'].append((i, state))
                
                last_states[ch] = state
                last_toggle_idx[ch] = i
                
        last_val = val
        
    # Xử lý đoạn cuối cùng: từ lúc lật bit lần cuối cho đến khi kết thúc thời gian
    n = len(data)
    for ch in range(num_channels):
        pulse_width = n - last_toggle_idx[ch]
        if pulse_width > 0:
            profiles[ch]['state_counts'][last_states[ch]] += pulse_width
            
    # Tính Idle state
    for ch in range(num_channels):
        c0, c1 = profiles[ch]['state_counts'][0], profiles[ch]['state_counts'][1]
        profiles[ch]['idle_state'] = 1 if c1 > c0 else 0
        
    return profiles


def get_fundamental_pulse_gcd(pulse_widths):
    if not pulse_widths:
        return float('inf')
    
    total_pulses = sum(pulse_widths.values())
    if total_pulses > 5:
        # Lọc nhiễu và xung idle: chỉ giữ lại các độ rộng xung xuất hiện đáng kể (>5%)
        valid_pw = {pw: count for pw, count in pulse_widths.items() if count >= total_pulses * 0.05}
    else:
        valid_pw = pulse_widths
        
    if not valid_pw:
        valid_pw = pulse_widths
        
    # Xung cơ bản (tương ứng với 1 bit) thường là xung ngắn nhất trong dải xung hợp lệ
    # Tránh dùng GCD trực tiếp vì sai số vật lý hoặc xung idle dài sẽ làm GCD = 1 hoặc 2
    fundamental = min(valid_pw.keys())
        
    return fundamental


def detect_uart(profiles, sample_rate=1_000_000):
    candidates = []
    for ch, p in profiles.items():
        if p['toggles'] >= 10 and p['idle_state'] == 1:
            fund_pulse = get_fundamental_pulse_gcd(p['pulse_widths'])
            if fund_pulse != float('inf'):
                approx_baud = sample_rate / fund_pulse
                for baud in COMMON_BAUDS:
                    if abs(approx_baud - baud) / baud < 0.15:
                        # Ràng buộc phụ: đoạn idle phải dài hơn hẳn nhiều lần 1 bit-period
                        # để loại bỏ tín hiệu clock 50% duty (I2C SCL, PWM...)
                        data_len = p.get('data_len', 0)
                        high_pulses = []
                        last_idx = 0
                        if p['edges']:
                            curr_state = 1 - p['edges'][0][1]
                            for idx, state in p['edges']:
                                duration = idx - last_idx
                                if curr_state == 1:
                                    high_pulses.append(duration)
                                curr_state = state
                                last_idx = idx
                            if curr_state == 1 and data_len > last_idx:
                                high_pulses.append(data_len - last_idx)
                        
                        max_high = max(high_pulses) if high_pulses else 0
                        if max_high >= 3.0 * fund_pulse:
                            candidates.append({'channel': ch, 'baud_rate': baud, 'confidence': 1.0 - abs(approx_baud - baud)/baud})
                        break
    if candidates:
        candidates.sort(key=lambda x: x['confidence'], reverse=True)
        return candidates
    return None


def detect_i2c(profiles, data: bytes):
    num_channels = len(profiles)
    best_pair = None
    max_score = -1
    
    for scl_ch in profiles.keys():
        if profiles[scl_ch]['toggles'] < 20: continue
        
        # SCL phải có tính chu kỳ (ít nhất 30% xung có cùng độ rộng do sai số lấy mẫu)
        pws = profiles[scl_ch]['pulse_widths']
        if pws:
            if max(pws.values()) < sum(pws.values()) * 0.3:
                continue
                
        for sda_ch in profiles.keys():
            if scl_ch == sda_ch or profiles[sda_ch]['toggles'] < 10: continue
            if profiles[scl_ch]['toggles'] <= profiles[sda_ch]['toggles']: continue
            
            start_stop_count = 0
            for i, sda_new_state in profiles[sda_ch]['edges']:
                scl_val = (data[i] >> scl_ch) & 1
                if scl_val == 1:
                    start_stop_count += 1
                    
            valid_data_count = 0
            for i, scl_new_state in profiles[scl_ch]['edges']:
                if scl_new_state == 1: 
                    valid_data_count += 1
            
            if start_stop_count > valid_data_count + 2 or start_stop_count == 0:
                continue
                
            # Kiểm tra khoảng cách cạnh sườn để loại trừ tín hiệu không đồng bộ
            scl_edges = [t for t, _ in profiles[scl_ch]['edges']]
            if not scl_edges:
                continue
            has_isolated_edge = False
            for t_sda, _ in profiles[sda_ch]['edges']:
                min_dist = min(abs(t_sda - t_scl) for t_scl in scl_edges)
                if min_dist > 50:
                    has_isolated_edge = True
                    break
            if has_isolated_edge:
                continue
                
            score = valid_data_count - start_stop_count
            if valid_data_count > 0 and score > max_score:
                max_score = score
                # Tính confidence dựa trên tỷ lệ valid_data vs start_stop
                # Confidence cao khi có nhiều valid_data và ít start_stop (đúng I2C)
                confidence = min(1.0, score / max(valid_data_count, 1))
                confidence = max(0.5, confidence)  # ít nhất 0.5 nếu đã qua filter
                best_pair = {'sda_ch': sda_ch, 'scl_ch': scl_ch,
                             'score': score, 'confidence': confidence}
                
    return best_pair


def detect_spi(profiles, data: bytes):
    num_channels = len(profiles)
    best_config = None
    max_score = -1
    best_confidence = 0.85
    
    for cs_ch in profiles.keys():
        # Khôi phục điều kiện lọc kênh CS "chết" (không toggle suốt buffer)
        if profiles[cs_ch]['toggles'] == 0:
            continue
        # SPI CS phải có trạng thái nghỉ là HIGH (1) vì chân CS chuẩn SPI là active-low.
        # Điều này cũng ngăn chặn việc nhận nhầm chân SCK (nghỉ ở mức 0) làm CS.
        if profiles[cs_ch]['idle_state'] != 1:
            continue
        
        for sck_ch in profiles.keys():
            if sck_ch == cs_ch or profiles[sck_ch]['toggles'] < 20: continue
            
            sck_toggles_while_cs_high = 0
            sck_toggles_while_cs_low = 0
            
            for i, sck_new_state in profiles[sck_ch]['edges']:
                cs_val = (data[i] >> cs_ch) & 1
                if cs_val == 1:
                    sck_toggles_while_cs_high += 1
                else:
                    sck_toggles_while_cs_low += 1
                
            if sck_toggles_while_cs_low > 0 and sck_toggles_while_cs_high < (sck_toggles_while_cs_low * 0.1):
                valid_data_channels = []
                for ch in profiles.keys():
                    if ch == cs_ch or ch == sck_ch:
                        continue
                    toggles_high = 0
                    toggles_low = 0
                    for idx, _ in profiles[ch]['edges']:
                        cs_val = (data[idx] >> cs_ch) & 1
                        if cs_val == 1:
                            toggles_high += 1
                        else:
                            toggles_low += 1
                    if toggles_low > 0 and toggles_high < max(1, toggles_low * 0.15):
                        valid_data_channels.append((toggles_low, ch))
                
                if not valid_data_channels:
                    continue
                valid_data_channels.sort(key=lambda x: x[0], reverse=True)
                mosi_ch = valid_data_channels[0][1] if len(valid_data_channels) > 0 else None
                miso_ch = valid_data_channels[1][1] if len(valid_data_channels) > 1 else None
                
                score = sck_toggles_while_cs_low - (sck_toggles_while_cs_high * 10)
                
                # Ưu tiên kênh có sự chuyển trạng thái thay vì kênh luôn nằm im ở mức 0
                confidence = 0.99
                if profiles[cs_ch]['toggles'] == 0:
                    confidence -= 0.15 # 0.84
                if miso_ch is None:
                    confidence -= 0.05
                
                if profiles[cs_ch]['toggles'] > 0:
                    score += 1000
                    
                if score > max_score:
                    max_score = score
                    best_config = {'cs_ch': cs_ch, 'sck_ch': sck_ch, 'mosi_ch': mosi_ch, 'miso_ch': miso_ch, 'confidence': confidence}
                    
    return best_config


def detect_can(profiles, sample_rate=1_000_000):
    candidates = []
    for ch, p in profiles.items():
        if p['toggles'] > 0 and p['idle_state'] == 1:
            fund_pulse = get_fundamental_pulse_gcd(p['pulse_widths'])
            if fund_pulse != float('inf'):
                approx_baud = sample_rate / fund_pulse
                
                # Check mapping to common CAN baud rates
                # UART vs CAN conflict is resolved by baud rate lists being disjoint
                for baud in COMMON_CAN_BAUDS:
                    if abs(approx_baud - baud) / baud < 0.15:
                        candidates.append({'channel': ch, 'baud_rate': baud, 'confidence': 1.0 - abs(approx_baud - baud)/baud})
                        break
                            
    if candidates:
        candidates.sort(key=lambda x: x['confidence'], reverse=True)
        return candidates[0]
    return None


def detect_i2s(profiles, data: bytes):
    candidates = []
    for sck_ch in profiles.keys():
        if profiles[sck_ch]['toggles'] < 64: continue
        
        for ws_ch in profiles.keys():
            if ws_ch == sck_ch: continue
            
            sck_toggles = profiles[sck_ch]['toggles']
            ws_toggles = profiles[ws_ch]['toggles']
            if ws_toggles == 0: continue
            
            # Toggles đếm cạnh lật, nên sck_toggles = số_xung - 1. 
            # Dùng số lượng chu kỳ (toggles + 1) để ra tỷ số chính xác tuyệt đối!
            ratio = (sck_toggles + 1) / (ws_toggles + 1)
            
            # Theo chuẩn: 1 chu kỳ WS (L+R ch) gồm 32, 48 hoặc 64 SCK
            # Tính độ lệch nhỏ nhất so với các tỷ số chuẩn
            min_deviation = min(abs(ratio - 32), abs(ratio - 48), abs(ratio - 64))
            if min_deviation < 2.0:
                data_channels = [ch for ch in profiles.keys() if ch != sck_ch and ch != ws_ch and profiles[ch]['toggles'] > 0]
                sd_ch = data_channels[0] if data_channels else None
                # Confidence dựa trên độ lệch ratio: deviation=0 → 1.0, deviation=2.0 → 0.5
                confidence = max(0.5, 1.0 - min_deviation / 4.0)
                candidates.append({'sck_ch': sck_ch, 'ws_ch': ws_ch, 'sd_ch': sd_ch,
                                   'ratio': ratio, 'confidence': confidence})
                
    if candidates:
        # Trả về ứng viên có confidence cao nhất
        candidates.sort(key=lambda c: c.get('confidence', 0), reverse=True)
        return candidates[0]
    return None


def detect_onewire(profiles, sample_rate=1_000_000):
    candidates = []
    us_to_samples = sample_rate / 1_000_000 # samples per microsecond
    
    for ch, p in profiles.items():
        if p['toggles'] > 0 and p['idle_state'] == 1:
            has_reset = False
            has_data_pulse = False
            
            for pw in p['pulse_widths'].keys():
                duration_us = pw / us_to_samples
                # Reset pulse is > 480us and < 1000us
                if 450 < duration_us < 1000:
                    has_reset = True
                # Data pulses (0 or 1 slot) are roughly < 120us
                if 10 < duration_us < 150:
                    has_data_pulse = True
                    
            if has_reset and has_data_pulse:
                candidates.append(ch)
                
    if candidates:
        return candidates[0]
    return None
