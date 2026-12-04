#!/usr/bin/env python3
"""Execute production GPS pipeline using JSON-java source and host Android adapters; never build an APK."""
import argparse
from pathlib import Path
import subprocess
import tempfile
from test_location_hub import STUBS as PLATFORM
from run_route_avoidance_graph import STUBS as GRAPH
ROOT=Path(__file__).resolve().parents[1]
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--json-source',required=True);args=parser.parse_args()
    with tempfile.TemporaryDirectory() as out:
        work=Path(out)
        for name,content in (GRAPH|PLATFORM).items():
            p=work/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(content)
        tests=ROOT/'tests/java';src=ROOT/'app/src/main/java'
        names=('GpsSystemPolicyTest','GpsSystemIntegrationTest')
        subprocess.run(['java','-m','jdk.compiler/com.sun.tools.javac.Main','-d',out,'-sourcepath',':'.join(map(str,[src,tests,Path(args.json_source).resolve(),work])),*[str(tests/('com/drivemate/app/'+name+'.java')) for name in names]],check=True)
        for name in names:subprocess.run(['java','-cp',out,'com.drivemate.app.'+name],check=True)
if __name__=='__main__':main()
