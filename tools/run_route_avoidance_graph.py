#!/usr/bin/env python3
"""Focused JVM graph proof; requires JSON-java source, never builds an APK.
Android clock/log adapters run on the host; SQLite operations fail if called.
No routing algorithms or domain policies are stubbed.
"""
from pathlib import Path
import argparse
import subprocess
import tempfile

STUBS = {'android/database/Cursor.java': 'package android.database; public interface Cursor extends AutoCloseable {boolean moveToFirst();boolean moveToNext();String getString(int i);long getLong(int i);double getDouble(int i);int getInt(int i);void close();}', 'android/database/sqlite/SQLiteDatabase.java': 'package android.database.sqlite; import android.database.Cursor; public class SQLiteDatabase {public static final int OPEN_READONLY=1,NO_LOCALIZED_COLLATORS=16; public static SQLiteDatabase openDatabase(String s,Object f,int flags){throw new UnsupportedOperationException("SQLite not exercised");} public Cursor rawQuery(String q,String[] args){throw new UnsupportedOperationException("SQLite not exercised");} public void close(){}}', 'android/os/SystemClock.java': 'package android.os; public final class SystemClock {public static long elapsedRealtime(){return System.nanoTime()/1000000;} public static long uptimeMillis(){return elapsedRealtime();}}', 'android/util/Log.java': 'package android.util; public final class Log {public static int i(String tag,String message){return 0;}}', 'android/util/LruCache.java': 'package android.util; public class LruCache<K,V> {public LruCache(int size){} public V get(K key){throw new UnsupportedOperationException("SQLite router not exercised");}public V put(K key,V value){throw new UnsupportedOperationException("SQLite router not exercised");}}'}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--json-source',required=True,help='JSON-java src/main/java directory')
    parser.add_argument('--test',choices=['avoidance','eta','coverage'],default='avoidance')
    args=parser.parse_args()
    root=Path(__file__).resolve().parents[1]
    json_source=Path(args.json_source).resolve()
    if not (json_source/'org/json/JSONObject.java').is_file():
        parser.error('JSON-java source directory unavailable')
    test={'eta':'EtaRouteIntegrationTest','avoidance':'RouteAvoidanceGraphTest','coverage':'RegionalCoverageGraphTest'}[args.test]
    with tempfile.TemporaryDirectory() as temp:
        work=Path(temp)
        for name,text in STUBS.items():
            p=work/'stubs'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text)
        sources=':'.join(map(str,[root/'app/src/main/java',root/'tests/java',json_source,work/'stubs']))
        subprocess.run(['java','-m','jdk.compiler/com.sun.tools.javac.Main','-d',str(work/'classes'),
                        '-sourcepath',sources,str(root/('tests/java/com/drivemate/app/'+test+'.java'))],check=True)
        subprocess.run(['java','-cp',str(work/'classes'),'com.drivemate.app.'+test],check=True)
if __name__=='__main__':
    main()
