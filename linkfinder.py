#!/usr/bin/env python
# Python 3
# LinkFinder
# By Gerben_Javado

# Fix webbrowser bug for MacOS
import os
os.environ["BROWSER"] = "open"

# Import libraries
import re, sys, glob, html, argparse, jsbeautifier, webbrowser, subprocess, base64, ssl, xml.etree.ElementTree

from gzip import GzipFile
from string import Template

try:
    from StringIO import StringIO
    readBytesCustom = StringIO
except ImportError:
    from io import BytesIO
    readBytesCustom = BytesIO

try:
    # Python 3
    from urllib.request import Request, urlopen, build_opener, install_opener, ProxyHandler, HTTPBasicAuthHandler
    from urllib.error import URLError
except ImportError:
    # Python 2 fallback (si fuera necesario, pero ya es obsoleto)
    from urllib2 import Request, urlopen, build_opener, install_opener, ProxyHandler
    from urllib2 import URLError

# Regex used
regex_str = r"""

  (?:"|')                               # Start newline delimiter

  (
    ((?:[a-zA-Z]{1,10}://|//)           # Match a scheme [a-Z]*1-10 or //
    [^"'/]{1,}\.                        # Match a domainname (any character + dot)
    [a-zA-Z]{2,}[^"']{0,})              # The domainextension and/or path

    |

    ((?:/|\.\./|\./)                    # Start with /,../,./
    [^"'><,;| *()(%%$^/\\\[\]]          # Next character can't be...
    [^"'><,;|()]{1,})                   # Rest of the characters can't be

    |

    ([a-zA-Z0-9_\-/]{1,}/               # Relative endpoint with /
    [a-zA-Z0-9_\-/.]{1,}                # Resource name
    \.(?:[a-zA-Z]{1,4}|action)          # Rest + extension (length 1-4 or action)
    (?:[\?|#][^"|']{0,}|))              # ? or # mark with parameters

    |

    ([a-zA-Z0-9_\-/]{1,}/               # REST API (no extension) with /
    [a-zA-Z0-9_\-/]{3,}                 # Proper REST endpoints usually have 3+ chars
    (?:[\?|#][^"|']{0,}|))              # ? or # mark with parameters

    |

    ([a-zA-Z0-9_\-]{1,}                 # filename
    \.(?:php|asp|aspx|jsp|json|
         action|html|js|txt|xml)        # . + extension
    (?:[\?|#][^"|']{0,}|))              # ? or # mark with parameters

  )

  (?:"|')                               # End newline delimiter

"""

context_delimiter_str = "\n"

def parser_error(errmsg):
    '''
    Error Messages
    '''
    print("Usage: python %s [Options] use -h for help" % sys.argv[0])
    print("Error: %s" % errmsg)
    sys.exit()


def parser_input(input):
    '''
    Parse Input
    '''

    # Method 0 - Read from stdin and process immediately (like bash script)
    if input == "-":
        try:
            import sys
            processed_any = False
            for line in sys.stdin:
                line = line.strip()
                if line and line.startswith(('http://', 'https://')):
                    processed_any = True
                    # Process each URL immediately like the bash script does
                    print(f"\033[32m[+]\033[0m URL: \033[33m{line}\033[0m")
                    try:
                        file = send_request(line)
                        if file:
                            endpoints = parser_file(file, regex_str, 0, args.regex)  # mode=0 for CLI
                            # Show endpoints without URL prefix (URL already shown above)
                            for endpoint in endpoints:
                                endpoint_link = html.escape(endpoint["link"]).encode(
                                    'ascii', 'ignore').decode('utf8')
                                print(endpoint_link)
                    except Exception as e:
                        # Skip errors silently for faster processing
                        pass
        except (KeyboardInterrupt, EOFError):
            pass
        
        if not processed_any:
            parser_error("No valid URLs found in stdin")
        
        # Return empty list since we already processed everything
        return []

    # Method 1 - URL
    if input.startswith(('http://', 'https://',
                         'file://', 'ftp://', 'ftps://')):
        return [input]

    # Method 2 - URL Inspector Firefox
    if input.startswith('view-source:'):
        return [input[12:]]

    # Method 3 - Burp file
    if args.burp:
        jsfiles = []
        items = xml.etree.ElementTree.fromstring(open(args.input, "r").read())

        for item in items:
            jsfiles.append({"js":base64.b64decode(item.find('response').text).decode('utf-8',"replace"), "url":item.find('url').text})
        return jsfiles

    # Method 4 - Folder with a wildcard
    if "*" in input:
        paths = glob.glob(os.path.abspath(input))
        file_paths = [p for p in paths if os.path.isfile(p)]
        for index, path in enumerate(file_paths):
            file_paths[index] = "file://%s" % path
        return (file_paths if len(file_paths) > 0 else parser_error('Input with wildcard does \
        not match any files.'))

    # Method 5 - Local file
    path = "file://%s" % os.path.abspath(input)
    return [path if os.path.exists(input) else parser_error("file could not \
be found (maybe you forgot to add http/https).")]


def send_request(url):
    '''
    Send requests with optional SSL verification and proxy support
    '''
    q = Request(url)

    q.add_header('User-Agent', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) \
        AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.36')
    q.add_header('Accept', 'text/html,\
        application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8')
    q.add_header('Accept-Language', 'en-US,en;q=0.8')
    q.add_header('Accept-Encoding', 'gzip')
    q.add_header('Cookie', args.cookies)

    # Selección de contexto SSL
    sslcontext = ssl._create_unverified_context() if args.ignore_ssl else ssl.create_default_context()

    # Configuración de proxy y autenticación
    if args.proxy:
        proxy_handler = ProxyHandler({'http': args.proxy, 'https': args.proxy})
        if args.proxy_auth:
            proxy_user, proxy_pass = args.proxy_auth.split(':', 1)
            auth_handler = HTTPBasicAuthHandler()
            auth_handler.add_password(None, args.proxy, proxy_user, proxy_pass)
            opener = build_opener(proxy_handler, auth_handler)
        else:
            opener = build_opener(proxy_handler)
        install_opener(opener)

    try:
        response = urlopen(q, timeout=args.timeout, context=sslcontext)
    except Exception as e:
        # Don't print connection errors for faster processing
        return ""

    if response.info().get('Content-Encoding') == 'gzip':
        data = GzipFile(fileobj=readBytesCustom(response.read())).read()
    elif response.info().get('Content-Encoding') == 'deflate':
        data = response.read().read()
    else:
        data = response.read()

    return data.decode('utf-8', 'replace')

def getContext(list_matches, content, include_delimiter=0, context_delimiter_str="\n"):
    '''
    Parse Input
    list_matches:       list of tuple (link, start_index, end_index)
    content:            content to search for the context
    include_delimiter   Set 1 to include delimiter in context
    '''
    items = []
    for m in list_matches:
        match_str = m[0]
        match_start = m[1]
        match_end = m[2]
        context_start_index = match_start
        context_end_index = match_end
        delimiter_len = len(context_delimiter_str)
        content_max_index = len(content) - 1

        while content[context_start_index] != context_delimiter_str and context_start_index > 0:
            context_start_index = context_start_index - 1

        while content[context_end_index] != context_delimiter_str and context_end_index < content_max_index:
            context_end_index = context_end_index + 1

        if include_delimiter:
            context = content[context_start_index: context_end_index]
        else:
            context = content[context_start_index + delimiter_len: context_end_index]

        item = {
            "link": match_str,
            "context": context
        }
        items.append(item)

    return items

def is_noise_endpoint(endpoint):
    '''
    Filter out common noise patterns while preserving important endpoints
    '''
    endpoint = endpoint.lower().strip()
    
    # Skip empty or very short endpoints
    if len(endpoint) < 2:
        return True
    
    # Comprehensive timezone patterns
    timezone_patterns = [
        # Continents
        'africa/', 'america/', 'europe/', 'asia/', 'pacific/', 'indian/', 'atlantic/',
        'antarctica/', 'arctic/',
        # Common timezone prefixes
        'us/', 'canada/', 'mexico/', 'brazil/', 'chile/', 'gmt', 'utc', 'est', 'pst', 'cst', 'mst',
        # SystemV timezones
        'systemv/',
        # Specific common timezones that might not match continent patterns
        'cet', 'eet', 'wet', 'jst', 'kst', 'ist', 'hkt', 'sgt', 'aest', 'nzst'
    ]
    
    # More comprehensive timezone matching
    if any(endpoint.startswith(tz) for tz in timezone_patterns):
        return True
    
    # Match timezone format patterns (Continent/City)
    if '/' in endpoint and len(endpoint.split('/')) == 2:
        continent, city = endpoint.split('/')
        # Check if it looks like a timezone (continent is known and city is capitalized)
        known_continents = ['africa', 'america', 'europe', 'asia', 'pacific', 'indian', 'atlantic', 'antarctica', 'arctic']
        if continent in known_continents and city and city[0].isupper():
            return True
    
    # Date format patterns
    date_patterns = [
        'mm/dd/yyyy', 'dd/mm/yyyy', 'yyyy/mm/dd', 'dd/m/yyyy', 'mm/d/yyyy',
        'd/m/yyyy', 'm/d/yyyy', 'yyyy/m/d', 'yyyy-mm-dd', 'dd-mm-yyyy'
    ]
    if endpoint in date_patterns:
        return True
    
    # Static file extensions (but keep if they're in interesting paths)
    static_extensions = ['.png', '.jpg', '.jpeg', '.gif', '.css', '.ico', '.svg', '.woff', '.ttf', '.eot']
    if any(endpoint.endswith(ext) for ext in static_extensions):
        # Keep if it's in an API-like path or has parameters
        if not any(keyword in endpoint for keyword in ['/api/', '/v1/', '/v2/', '/admin/', '?', '&']):
            return True
    
    # Generic/test paths
    generic_paths = [
        './', '../', '/a/', '/a/b', '/a/i', '/abc/', 'test/', 'example.com',
        'localhost', '127.0.0.1', 'http://www.w3.org/', 'https://www.w3.org/'
    ]
    if any(endpoint.startswith(generic) or endpoint == generic.rstrip('/') for generic in generic_paths):
        return True
    
    # Very generic single words/letters
    if len(endpoint) <= 3 and endpoint.isalpha():
        return True
    
    return False

def parser_file(content, regex_str, mode=1, more_regex=None, no_dup=1):
    '''
    Parse Input
    content:    string of content to be searched
    regex_str:  string of regex (The link should be in the group(1))
    mode:       mode of parsing. Set 1 to include surrounding contexts in the result
    more_regex: string of regex to filter the result
    no_dup:     remove duplicated link (context is NOT counted)

    Return the list of ["link": link, "context": context]
    The context is optional if mode=1 is provided.
    '''
    global context_delimiter_str

    if mode == 1:
        # Beautify
        if len(content) > 1000000:
            content = content.replace(";",";\r\n").replace(",",",\r\n")
        else:
            content = jsbeautifier.beautify(content)

    regex = re.compile(regex_str, re.VERBOSE)

    if mode == 1:
        all_matches = [(m.group(1), m.start(0), m.end(0)) for m in re.finditer(regex, content)]
        items = getContext(all_matches, content, context_delimiter_str=context_delimiter_str)
    else:
        items = [{"link": m.group(1)} for m in re.finditer(regex, content)]

    if no_dup:
        # Remove duplication
        all_links = set()
        no_dup_items = []
        for item in items:
            if item["link"] not in all_links:
                all_links.add(item["link"])
                no_dup_items.append(item)
        items = no_dup_items

    # Match Regex and optionally filter noise
    filtered_items = []
    for item in items:
        # Skip noise endpoints only if --filter is enabled
        if args.filter and is_noise_endpoint(item["link"]):
            continue
            
        # Remove other capture groups from regex results
        if more_regex:
            if re.search(more_regex, item["link"]):
                filtered_items.append(item)
        else:
            filtered_items.append(item)

    return filtered_items

def cli_output(endpoints, source_url=None):
    '''
    Output to CLI
    '''
    for endpoint in endpoints:
        endpoint_link = html.escape(endpoint["link"]).encode(
            'ascii', 'ignore').decode('utf8')
        if source_url:
            print(f"[{source_url}] {endpoint_link}")
        else:
            print(endpoint_link)


def html_save(html):
    '''
    Save as HTML file and open in the browser
    '''
    hide = os.dup(1)
    os.close(1)
    os.open(os.devnull, os.O_RDWR)
    try:
        s = Template(open('%s/template.html' % sys.path[0], 'r').read())

        text_file = open(args.output, "wb")
        text_file.write(s.substitute(content=html).encode('utf8'))
        text_file.close()

        print("URL to access output: file://%s" % os.path.abspath(args.output))
        file = "file:///%s" % os.path.abspath(args.output)
        if sys.platform == 'linux' or sys.platform == 'linux2':
            subprocess.call(["xdg-open", file])
        else:
            webbrowser.open(file)
    except Exception as e:
        print("Output can't be saved in %s \
            due to exception: %s" % (args.output, e))
    finally:
        os.dup2(hide, 1)

def check_url(url):
    nopelist = ["node_modules", "jquery.js"]
    if url[-3:] == ".js":
        words = url.split("/")
        for word in words:
            if word in nopelist:
                return False
        if url[:2] == "//":
            url = "https:" + url
        if url[:4] != "http":
            if url[:1] == "/":
                url = args.input + url
            else:
                url = args.input + "/" + url
        return url
    else:
        return False

if __name__ == "__main__":
    # Parse command line
    parser = argparse.ArgumentParser()
    parser.add_argument("-d", "--domain",
                        help="Input a domain to recursively parse all javascript located in a page",
                        action="store_true")
    parser.add_argument("-i", "--input",
                        help="Input a: URL, file or folder. \
                        For folders a wildcard can be used (e.g. '/*.js'). \
                        Use '-' to read URLs from stdin.",
                        required=False, action="store", default="-")
    parser.add_argument("-o", "--output",
                        help="Where to save the file, \
                        including file name. Default: output.html",
                        action="store", default="output.html")
    parser.add_argument("-r", "--regex",
                        help="RegEx for filtering purposes \
                        against found endpoint (e.g. ^/api/)",
                        action="store")
    parser.add_argument("-b", "--burp",
                        help="",
                        action="store_true")
    parser.add_argument("-c", "--cookies",
                        help="Add cookies for authenticated JS files",
                        action="store", default="")
    default_timeout = 5
    parser.add_argument("-t", "--timeout",
                        help="How many seconds to wait for the server to send data before giving up (default: " + str(default_timeout) + " seconds)",
                        default=default_timeout, type=int, metavar="<seconds>")
    ##### Custom
    parser.add_argument('--ignore-ssl', action='store_true',
                    help='Ignorar errores de certificado SSL')
    parser.add_argument('--proxy', help='Proxy URL (ej: http://host:port)')
    parser.add_argument('--proxy-auth', help='Credenciales proxy user:pass')
    parser.add_argument('--filter', action='store_true',
                    help='Enable noise filtering (remove timezones, date formats, static files, etc.)')
    #------
    args = parser.parse_args()

    if args.input != "-" and args.input[-1:] == "/":
        args.input = args.input[:-1]

    mode = 1
    if args.output == "cli":
        mode = 0

    # Convert input to URLs or JS files
    urls = parser_input(args.input)

    # Convert URLs to JS (skip if already processed via stdin)
    output = ''
    if not urls:  # If empty list (stdin was processed), exit early
        sys.exit(0)
        
    for url in urls:
        if not args.burp:
            try:
                file = send_request(url)
            except Exception as e:
                print(f"[!] Error procesando {url}: {e}")
                continue
        else:
            file = url['js']
            url = url['url']

        endpoints = parser_file(file, regex_str, mode, args.regex)
        if args.domain:
            for endpoint in endpoints:
                endpoint = html.escape(endpoint["link"]).encode('ascii', 'ignore').decode('utf8')
                endpoint = check_url(endpoint)
                if endpoint is False:
                    continue
                print("Running against: " + endpoint)
                print("")
                try:
                    file = send_request(endpoint)
                    new_endpoints = parser_file(file, regex_str, mode, args.regex)
                    if args.output == 'cli':
                        cli_output(new_endpoints, endpoint)
                    else:
                        output += '''
                        <h1>File: <a href="%s" target="_blank" rel="nofollow noopener noreferrer">%s</a></h1>
                        ''' % (html.escape(endpoint), html.escape(endpoint))

                        for endpoint2 in new_endpoints:
                            url = html.escape(endpoint2["link"])
                            header = "<div><a href='%s' class='text'>%s" % (
                                html.escape(url),
                                html.escape(url)
                            )
                            body = "</a><div class='container'>%s</div></div>" % html.escape(
                                endpoint2["context"]
                            )
                            body = body.replace(
                                html.escape(endpoint2["link"]),
                                "<span style='background-color:yellow'>%s</span>" %
                                html.escape(endpoint2["link"])
                            )
                            output += header + body
                except Exception as e:
                    print("Invalid input defined or SSL error for: " + endpoint)
                    continue

        if args.output == 'cli':
            # Show file header first, then endpoints below (like stdin format)
            print(f"\033[32m[+]\033[0m File: \033[33m{url}\033[0m")
            for endpoint in endpoints:
                endpoint_link = html.escape(endpoint["link"]).encode(
                    'ascii', 'ignore').decode('utf8')
                print(endpoint_link)
        else:
            output += '''
                <h1>File: <a href="%s" target="_blank" rel="nofollow noopener noreferrer">%s</a></h1>
                ''' % (html.escape(url), html.escape(url))

            for endpoint in endpoints:
                url = html.escape(endpoint["link"])
                header = "<div><a href='%s' class='text'>%s" % (
                    html.escape(url),
                    html.escape(url)
                )
                body = "</a><div class='container'>%s</div></div>" % html.escape(
                    endpoint["context"]
                )
                body = body.replace(
                    html.escape(endpoint["link"]),
                    "<span style='background-color:yellow'>%s</span>" %
                    html.escape(endpoint["link"])
                )

                output += header + body

    if args.output != 'cli':
        html_save(output)
