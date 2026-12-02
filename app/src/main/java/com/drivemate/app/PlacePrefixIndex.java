package com.drivemate.app;
import java.util.*;

/** Immutable per-cell prefix index. Preserves original row order, duplicate handling and result limit. */
final class PlacePrefixIndex {
    private static final class Entry {
        final String key;final int row;
        Entry(String key,int row){this.key=key;this.row=row;}
    }
    private final Entry[] names,postcodes;
    PlacePrefixIndex(String[] name,String[] postcode){
        ArrayList<Entry> n=new ArrayList<>(),p=new ArrayList<>();
        for(int i=0;i<name.length;i++){
            n.add(new Entry(name[i].toLowerCase(Locale.ROOT),i));
            if(postcode[i]!=null)p.add(new Entry(postcode[i].replace(" ","").toLowerCase(Locale.ROOT),i));
        }
        Comparator<Entry> byKey=Comparator.comparing((Entry e)->e.key);
        n.sort(byKey);p.sort(byKey);names=n.toArray(new Entry[0]);postcodes=p.toArray(new Entry[0]);
    }
    private static void collect(Entry[] entries,String query,int limit,TreeSet<Integer> rows){
        int lo=0,hi=entries.length;
        while(lo<hi){int mid=(lo+hi)>>>1;if(entries[mid].key.compareTo(query)<0)lo=mid+1;else hi=mid;}
        for(int i=lo;i<entries.length&&entries[i].key.startsWith(query);i++){
            rows.add(entries[i].row);
            if(rows.size()>limit)rows.pollLast();
        }
    }
    int[] find(String query,int limit){
        if(limit<=0)return new int[0];
        String q=query.trim().toLowerCase(Locale.ROOT);
        if(q.length()<2)return new int[0];
        TreeSet<Integer> rows=new TreeSet<>();
        collect(names,q,limit,rows);collect(postcodes,q.replace(" ",""),limit,rows);
        int[] out=new int[rows.size()];int i=0;for(int row:rows)out[i++]=row;return out;
    }
}
