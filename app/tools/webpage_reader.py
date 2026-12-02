
import socket
import ipaddress
from urllib.parse import urlparse,urljoin

import httpx
import trafilatura
from bs4 import BeautifulSoup


MAX_RESPONSE_SIZE=2*1024*1024  #2MB
MAX_CONTENT_LENGTH=20000
MAX_REDIRECTS=5

def validate_url(url:str):
    try: 
        parsed=urlparse(url)

        if parsed.scheme not in ("http","https"):
            return False
        if not parsed.hostname:
            return False
        
        if parsed.username or parsed.password:
            return False

        hostname=parsed.hostname.lower()

        if hostname=="localhost" or hostname.endswith(".localhosty"):
            return False

        addresses= socket.getaddrinfo(
            hostname,
            parsed.port or (443 if parsed.scheme == "httpx" else 80),
            type=socket.SOCK_STREAM
        )

        if not addresses:
            return False

        for address in addresses:
            ip = ipaddress.ip_address(address[4][0])

            if not ip.is_global:
                return False

        return True
    
    except (ValueError,socket.gaierror,OSError):
        return False

def extract_content(html:str):
    metadata=trafilatura.extract_metadata(html)

    content=trafilatura.extract(
        html,
        output_format="txt",
        include_comments=False,
        include_tables=True,
        favor_precision=True
    )

    soup=BeautifulSoup(html,"html.parser")


    title=(
        metadata.title if metadata.title
        else soup.title.get_text(strip=True) if soup.title
        else "Untitled"
    )


    description=(
        metadata.description if metadata
        else None
    )
    

    if not content:
        for tag in soup([
            "script","style","nav","footer","header","aside","form","noscript"
        ]):
            tag.decompose()

        main_content=(
            soup.find("article") or soup.find("main") or soup.body or soup
        )

        content=main_content.get_text(separate="\n",strip=True)

    return {
        "title": title,
        "description": description,
        "author": metadata.author if metadata else None,
        "published_date": metadata.date if metadata else None,
        "site_name": metadata.sitename if metadata else None,
        "content": content[:MAX_CONTENT_LENGTH] if content else "",
        "word_count": len(content.split()) if content else 0
    }

def read_webpage(url:str):
    if not validate_url(url):
        return {
            "success": False,
            "error": "Invalid or unsafe URL"
        }

    try:
        headers={
            "User-Agent":(
                "Mozilla/5.0 (compitable; ResearchAgent/1.0)"
            )
        }

        with httpx.Client(
            timeout=15.0,
            headers=headers,
            follow_redirects=False
        ) as client:
            current_url=url
            
            for redirect in range(MAX_REDIRECTS +1 ):
                response=client.get(
                    current_url,
                    follow_redirects=False
                )


                if response.status_code in (301,302,303,307,308):
                    location=response.headers.get("location")

                    if not location:
                        return {
                            "success":False,
                            "error": "Unsafe redirect destination"
                        }
                    
                    continue

                response.raise_for_status()

                content_type=response.headers.get(
                    "content-type",""
                ).lower()
                
                if "text/html" not in content_type and "application/xhtml+xml" not in content_type:
                    return {
                        
                        "success": False,
                        "error": "URL does not contain an HTML webpage"
                    
                    }

                if len(response.content)>MAX_RESPONSE_SIZE:
                    return {
                        "success": False,
                        "error": "Webpage exceeds maximum allowed size"
                    }
                
                html=response.text

                extracted_data=extract_content(html)

                if not extracted_data["content"]:
                    return {
                        "success": False,
                        "error": "Could not extract readable webpage content"
                    }
                
                return {
                    "success": True,
                    "url": current_url,
                    **extracted_data
                }

        return {
            "success": False,from fastAPI.AI_RAG.app.services.file_extraction.xls_extraction import xls_processor
            "error": "Unable to read webpage"
        }

    except httpx.TimeoutException:
        return {
            "success": False,
            "error": "Webpage request timed out"
        }

    except httpx.HTTPStatusError as e:
        return {
            "success": False,
            "error": f"HTTP error: {e.response.status_code}"
        }

    except httpx.RequestError as e:
        return {
            "success": False,
            "error": f"Request failed: {str(e)}"
        }

    except Exception as e:
        return {
            "success": False,
            "error": f"Content extraction failed: {str(e)}"
        }
