import ipaddress
import socket
import ssl
from concurrent.futures import Future, wait
from threading import BoundedSemaphore, Thread
from datetime import date
import requests
import whois
from app.checks.ugc import result

# Bound concurrency even when a resolver ignores its socket timeout.
slots = BoundedSemaphore(8)
LOOKUP_SECONDS = 5

def submit_lookup(function, host):
    future = Future()
    if not slots.acquire(blocking=False):
        future.set_exception(TimeoutError())
        return future

    def run():
        try:
            future.set_result(function(host))
        except Exception as error:
            future.set_exception(error)
        finally:
            slots.release()

    Thread(target=run, daemon=True).start()
    return future

def tls(host):
    # Pin the checked public IP for the handshake. Never follow a submitted URL path.
    for family, _, _, _, address in socket.getaddrinfo(host,443,type=socket.SOCK_STREAM):
        ip = ipaddress.ip_address(address[0])
        if not ip.is_global or ip.is_multicast:
            continue
        with socket.socket(family, socket.SOCK_STREAM) as sock:
            sock.settimeout(3)
            sock.connect(address)
            with ssl.create_default_context().wrap_socket(sock, server_hostname=host) as secure:
                return "Certificate valid until " + secure.getpeercert()["notAfter"]
    raise ValueError("No public address")

def registration(domain):
    url = "https://rdap.org/domain/" + domain
    try:
        response = requests.get(url,timeout=3)
        response.raise_for_status()
        data = response.json()
        created = next(e["eventDate"][:10] for e in data["events"] if e["eventAction"]=="registration")
        registrar = next((v[3] for entity in data.get("entities",[]) if "registrar" in entity.get("roles",[])
                          for v in entity.get("vcardArray",[None,[]])[1] if v[0]=="fn"), "")
        return created, registrar, "RDAP", url
    except (requests.RequestException, KeyError, StopIteration, ValueError, TypeError, IndexError):
        info = whois.whois(domain, timeout=4)
        created = info.creation_date
        if isinstance(created, list):
            created = min(created)
        return created.date().isoformat(), info.registrar, "WHOIS", "https://lookup.icann.org/en/lookup?name="+domain

def check(host,year):
    if not host:
        return [result("Website", "unknown", "No registered website available for this name.",
                       "Domain registration", "https://lookup.icann.org/")]
    parts = host.split(".")
    suffix = ".".join(parts[-2:])
    depth = 3 if suffix in {"ac.in","edu.in","co.in","org.in","res.in","gov.in","net.in","nic.in","gen.in","firm.in"} else 2
    domain = ".".join(parts[-depth:])
    website = "https://" + host
    tasks = [submit_lookup(tls,host), submit_lookup(registration,domain)]
    wait(tasks, timeout=LOOKUP_SECONDS)
    checks = []
    try:
        detail = tasks[0].result(timeout=0)
        checks.append(result("Website certificate","pass",detail,host,website))
    except ssl.SSLCertVerificationError:
        checks.append(result("Website certificate","fail","Certificate verification failed.",host,website))
    except Exception:
        checks.append(result("Website certificate","unknown","Public TLS connection unavailable or timed out.",host,website))
    try:
        created, registrar, source, url = tasks[1].result(timeout=0)
        age = (date.today()-date.fromisoformat(created)).days / 365.25
        detail = f"{domain} registered {created} ({age:.1f} years). Registrar: {registrar or 'undisclosed'}."
        if year and year.isdigit():
            detail += f" AISHE university year: {year}. Websites can be newer than institutions."
        if suffix in ("ac.in","edu.in"):
            detail += " Indian academic suffix."
        checks.append(result("Domain registration","pass",detail,source,url))
    except Exception:
        checks.append(result("Domain registration","unknown","Registration lookup unavailable or timed out.",
                             "RDAP / WHOIS","https://rdap.org/domain/"+domain))
    return checks
