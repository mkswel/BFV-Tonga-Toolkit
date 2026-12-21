using System;
using System.Collections.Generic;
using System.Net.NetworkInformation;
using System.Text;

namespace Longa {
internal sealed class RouteHistory {
    readonly List<RouteRecord> records=new List<RouteRecord>();
    int sequence;
    public RouteRecord Begin(int room,Session before){
        var item=new RouteRecord(++sequence,room,before.AttemptStamp);
        records.Add(item);
        if(records.Count>5)records.RemoveAt(0);
        return item;
    }
    public string Report(Session game){
        var b=new StringBuilder("好友端路由（本次打开工具后，最多五次）\r\n");
        if(records.Count==0)b.AppendLine("尚未启动路由。");
        foreach(var rec in records)b.AppendLine(rec.Report());
        b.AppendLine("游戏加入历史（独立记录，可能早于路由启用或发生在停止后）");
        b.AppendLine(game==null?"游戏日志暂不可读。":game.Attempts==""?"未见加入记录。":game.Attempts);
        b.Append("命中次数按连接日志统计。临时网卡统计包含其他流量，两者均无法确认房主收包。");
        return b.ToString();
    }
}

internal sealed class RouteRecord {
    readonly object gate=new object();
    readonly string title;
    string stamp,joins="",ready="",first="",port="",stop="",errors="";
    int matches,errorCount;
    long rx=-1,tx=-1,rxDelta=-1,txDelta=-1;
    static string Time(){return DateTime.Now.ToString("HH:mm:ss.fff");}
    public RouteRecord(int no,int id,string before){
        title="路由 "+no+"  #"+id+"  "+Time()+" 启用";
        stamp=before;
    }
    public void Observe(Session s){
        if(s.JoinCount==0||stamp==s.AttemptStamp)return;
        stamp=s.AttemptStamp;
        joins=joins==""?s.AttemptTime:joins+", "+s.AttemptTime;
        if(joins.Length>58)joins=joins.Substring(joins.Length-58);
    }
    public void Ready(){if(ready=="")ready=Time();}
    public void Port(){lock(gate){if(port=="")port=Time();}}
    public void Match(){lock(gate){if(matches++==0)first=Time();}}
    public void Stop(string reason){lock(gate){stop=Time()+" 停止  "+reason;}}
    public void Error(string category){
        lock(gate){
            if(stop!="")return;
            if(++errorCount<=4)errors+="\r\n  "+Time()+"  "+category;
        }
    }
    public void Sample(){
        try{
            foreach(var nic in NetworkInterface.GetAllNetworkInterfaces()){
                if(nic.Name!=MatchPlan.Tunnel)continue;
                var stats=nic.GetIPv4Statistics();
                Counters(stats.BytesReceived,stats.BytesSent);
                break;
            }
        }catch(Exception){/* Optional interface statistics can disappear at shutdown. */}
    }
    internal void Counters(long received,long sent){
        if(rx>=0&&received>=rx&&sent>=tx){
            rxDelta=received-rx;txDelta=sent-tx;
        }else{
            rx=received;tx=sent;rxDelta=txDelta=-1;
        }
    }
    public string Report(){
        lock(gate){
            return title+"  "+(ready==""?"未确认就绪":ready+" 就绪")+
                "\r\n  启用期间读到的新加入时间 "+(joins==""?"无":joins)+
                "\r\n  游戏端口 UDP "+(port==""?"未记录":port)+"  BFV 规则命中 "+matches+" 次"+
                (first==""?"":"  首次 "+first)+
                "\r\n  临时网卡增量 "+(rxDelta<0?"无可用统计":"收 "+rxDelta+" 字节  发 "+txDelta+" 字节")+
                "\r\n  组件错误 "+errorCount+" 次"+(errorCount>4?"（仅显示前四次）":"")+errors+
                "\r\n  "+(stop==""?"未停止":stop);
        }
    }
}
}
