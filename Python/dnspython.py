import dns.resolver

def get_dns_records(domain):
    records = {}
    try:
        answers_a = dns.resolver.resolve(domain, 'A')
        records['A'] = [r.to_text() for r in answers_a]
    except Exception as e:
        records['A'] = f'Error: {e}'

    try:
        answers_mx = dns.resolver.resolve(domain, 'MX')
        records['MX'] = [r.to_text() for r in answers_mx]
    except Exception as e:
        records['MX'] = f'Error: {e}'
    
    try:
        answers_ns = dns.resolver.resolve(domain, 'NS')
        records['NS'] = [r.to_text() for r in answers_ns]
    except Exception as e:
        records['NS'] = f'Error: {e}'
    
    return records

if __name__ == "__main__":
    domain = "gorillac.net"
    dns_records = get_dns_records(domain)
    for record_type, value in dns_records.items():
        print(f"{record_type} Records: {value}")
