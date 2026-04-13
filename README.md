# LinkFinder Enhanced

<img src="https://user-images.githubusercontent.com/18099289/62728809-f98b0900-ba1c-11e9-8dd8-67111263a21f.png" width=650px>

## About LinkFinder

LinkFinder is a Python script designed to discover endpoints and their parameters in JavaScript files. This enhanced version includes advanced features like noise filtering, stdin processing, and improved output formatting for penetration testers and bug hunters.

### Key Features

- **Endpoint Discovery**: Find URLs, API endpoints, and file paths in JavaScript
- **Noise Filtering**: Filter out timezones, date formats, and static files with `--filter`
- **Stdin Processing**: Process URLs directly from pipes for seamless integration
- **Multiple Input Methods**: URLs, local files, directories with wildcards, Burp Suite files
- **Enhanced Output**: Clean formatting with source file tracking
- **SSL & Proxy Support**: Handle SSL errors and proxy configurations

### Regular Expression Patterns

The tool uses comprehensive regex patterns to find:

- **Full URLs**: `https://example.com/api/users`
- **Absolute URLs**: `/api/users`, `../config/settings`
- **Relative URLs with paths**: `api/v1/data.json`
- **Relative URLs**: `config.php`, `users.json`
- **API Endpoints**: `/v1/auth`, `/admin/panel`

## Installation

LinkFinder supports **Python 3**.

```bash
git clone https://github.com/yourusername/LinkFinder.git
cd LinkFinder
pip3 install -r requirements.txt
```

## Dependencies

```bash
pip3 install jsbeautifier
```

## Usage

### Command Line Options

Short Form | Long Form | Description
-----------|-----------|------------
-i | --input | Input: URL, file, folder, or '-' for stdin. Wildcards supported (e.g. '*.js')
-o | --output | Output: 'cli' for stdout, or filename for HTML output (default: output.html)
-r | --regex | RegEx filter for endpoints (e.g. '^/api/')
-d | --domain | Analyze entire domain and enumerate all JS files
-b | --burp | Process Burp Suite 'Save selected' file
-c | --cookies | Add cookies to requests
-t | --timeout | Request timeout in seconds (default: 5)
--ignore-ssl | Ignore SSL certificate errors
--proxy | Proxy URL (e.g. http://127.0.0.1:8080)
--proxy-auth | Proxy authentication (user:pass)
--filter | Enable noise filtering (removes timezones, date formats, static files)
-h | --help | Show help message

## Examples

### Basic Usage

**Single JavaScript file (online):**
```bash
python linkfinder.py -i https://example.com/app.js -o cli
```

**Single JavaScript file (local):**
```bash
python linkfinder.py -i /path/to/app.js -o cli
```

**Multiple files with wildcard:**
```bash
python linkfinder.py -i "*.js" -o cli
python linkfinder.py -i "/path/to/js/*.js" -o cli
```

### Advanced Usage

**With noise filtering (recommended):**
```bash
python linkfinder.py -i https://example.com/app.js -o cli --filter
```

**Process URLs from stdin (pipe integration):**
```bash
echo "https://example.com/app.js" | python linkfinder.py -o cli --filter
cat js_urls.txt | python linkfinder.py -o cli --filter
```

**Integration with other tools:**
```bash
# With getjs or similar tools
getjs https://example.com | python linkfinder.py -o cli --filter

# Process multiple URLs
cat << EOF | python linkfinder.py -o cli --filter
https://example.com/static/js/app.js
https://example.com/static/js/vendor.js
https://example.com/static/js/main.js
EOF
```

**With SSL and proxy support:**
```bash
python linkfinder.py -i https://example.com/app.js -o cli --ignore-ssl --proxy http://127.0.0.1:8080
```

**Domain analysis:**
```bash
python linkfinder.py -i https://example.com -d --filter
```

**Burp Suite integration:**
```bash
# 1. In Burp: Select JS files → Right click → Save selected items
# 2. Process the saved file:
python linkfinder.py -b -i burp_js_files.xml -o cli --filter
```

**Regex filtering for specific endpoints:**
```bash
python linkfinder.py -i https://example.com/app.js -o cli --filter -r "^/api/"
```

### Output Formats

**CLI Output (clean format):**
```
[+] URL: https://example.com/app.js
/api/users
/api/auth/login
/admin/dashboard
/v1/data.json

[+] URL: https://example.com/vendor.js
/config/settings
/assets/images/logo.png
```

**HTML Output:**
```bash
python linkfinder.py -i https://example.com/app.js -o report.html --filter
```

### Noise Filtering

The `--filter` flag removes common noise patterns:

- **Timezones**: `America/New_York`, `Europe/London`, `Asia/Tokyo`
- **Date formats**: `MM/DD/YYYY`, `DD/MM/YYYY`
- **Static files**: `.png`, `.css`, `.gif` (unless in API paths)
- **Generic paths**: `./`, `../`, `/a/`, `example.com`
- **XML namespaces**: `http://www.w3.org/2000/svg`

**Without filtering:**
```
America/New_York
Europe/London
MM/DD/YYYY
logo.png
/api/users
```

**With filtering:**
```
/api/users
```

### Batch Processing

**Process all JS files in a directory:**
```bash
for file in *.js; do
    echo "[+] Processing: $file"
    python linkfinder.py -i "$file" -o cli --filter
done
```

**Process with find:**
```bash
find /path/to/js -name "*.js" -exec python linkfinder.py -i {} -o cli --filter \;
```

## Integration Examples

### With Bug Bounty Workflows

```bash
# 1. Discover JS files
getjs https://example.com > js_urls.txt

# 2. Extract endpoints
cat js_urls.txt | python linkfinder.py -o cli --filter > endpoints.txt

# 3. Filter for API endpoints
cat endpoints.txt | grep -E "^/api/|^/v[0-9]+/" > api_endpoints.txt
```

### With Automation Scripts

```bash
#!/bin/bash
# endpoint_discovery.sh

domain="$1"
output_dir="results_$(date +%Y%m%d_%H%M%S)"
mkdir -p "$output_dir"

echo "[+] Discovering JS files for $domain"
getjs "$domain" > "$output_dir/js_urls.txt"

echo "[+] Extracting endpoints"
cat "$output_dir/js_urls.txt" | python linkfinder.py -o cli --filter > "$output_dir/endpoints.txt"

echo "[+] Results saved in $output_dir/"
echo "Total endpoints found: $(wc -l < "$output_dir/endpoints.txt")"
```

## Performance Tips

- Use `--filter` to reduce noise and focus on important endpoints
- Use `-t 5` or lower timeout for faster processing of unreachable URLs
- Process local files when possible to avoid network timeouts
- Use CLI output (`-o cli`) for faster processing without HTML generation

## Contributing

Feel free to submit issues and enhancement requests!
