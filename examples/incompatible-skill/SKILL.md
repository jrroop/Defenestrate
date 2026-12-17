# Example skill written on a Mac

Run the setup, then start the server.

```bash
export API_TOKEN=changeme
mkdir -p ~/data/cache
chmod +x ./setup.sh
./setup.sh && python3 server.py --port 8080 > /tmp/server.log 2>/dev/null
curl -s http://localhost:8080/health | grep ok
pbcopy < report.txt
sudo systemctl restart myservice
```
