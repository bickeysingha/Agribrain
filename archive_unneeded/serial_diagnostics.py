import psutil

port = 'COM13'

def gather_candidates():
    candidates = []
    print('Gathering process information...\n')
    keywords = ['arduino', 'streamlit', 'python', 'serial', 'com13', 'putty', 'teraterm', 'ide', 'code']
    for proc in psutil.process_iter(['pid','name','cmdline']):
        try:
            info = proc.info
            name = (info.get('name') or '')
            cmd = ' '.join(info.get('cmdline') or [])
            pid = info.get('pid')
            lower = (name + ' ' + cmd).lower()
            if any(k in lower for k in keywords):
                candidates.append((pid, name, cmd))
        except Exception:
            continue
    return candidates


def main():
    candidates = gather_candidates()
    if not candidates:
        print('No obvious candidate processes found with keywords; listing python/java processes for manual inspection:\n')
        for proc in psutil.process_iter(['pid','name','cmdline']):
            try:
                name = (proc.info.get('name') or '')
                if name.lower() in ('python.exe','python','java.exe','java'):
                    print(f"PID {proc.pid}: {name} - {' '.join(proc.info.get('cmdline') or [])}")
            except Exception:
                continue
    else:
        print('Likely candidate processes (PID, Name, Command line):\n')
        for pid, name, cmd in candidates:
            print(f"PID {pid}: {name} - {cmd}")

    print('\nAdditionally, try closing the Arduino IDE Serial Monitor, any terminal windows, or rebooting if the port remains locked.')


if __name__ == '__main__':
    main()
