"""Downloads the real log: 28 days of one server, 655,146 lines. From Loghub, licence CC BY 4.0, zenodo.org/records/8196385"""
import io
import tarfile
import urllib.request

URL = "https://zenodo.org/records/8196385/files/SSH.tar.gz?download=1"

if __name__ == "__main__":
    packed = urllib.request.urlopen(URL).read()
    tarfile.open(fileobj=io.BytesIO(packed)).extract("SSH.log", "data", filter="data")
