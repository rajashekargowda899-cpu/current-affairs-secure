
import truststore
truststore.inject_into_ssl()

import core
core.init()
for line in open("data/feeds.txt", encoding="utf-8"):
    url = line.strip()
    if url and not url.startswith("#"):
        print(url, "->", core.collect(url), "new articles")