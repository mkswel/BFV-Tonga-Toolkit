using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Net;
using System.Net.Sockets;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;

namespace Longa {
internal sealed class HostTrace {
    sealed class Ticket {
        internal IPAddress Source;
        internal string Label;
        internal HashSet<string> Stages=new HashSet<string>();
        internal DateTime Last=DateTime.UtcNow;
    }
    readonly Dictionary<string,Ticket> sessions=new Dictionary<string,Ticket>();
    readonly Dictionary<IPAddress,DateTime> queries=new Dictionary<IPAddress,DateTime>();
    readonly Queue<string> lines=new Queue<string>();
    readonly Dictionary<IPAddress,int> starts=new Dictionary<IPAddress,int>();
    int room,player;
    string file;
    internal string FileName {get{lock(this)return file;}}
    internal void Open(){
        lock(this){
            try{
                var dir=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"LongaBFV","logs");
                Directory.CreateDirectory(dir);
                file=Path.Combine(dir,"host-"+DateTime.Now.ToString("yyyyMMdd-HHmmss-fff")+".log");
            }catch{file=null;}
            Write("房主开始监听。等待好友查房和新增真人记录。");
        }
    }
    internal void Write(string msg){
        lock(this){
            string line=DateTime.Now.ToString("HH:mm:ss.fff")+"  "+msg;
            lines.Enqueue(line);
            if(lines.Count>300)lines.Dequeue();
            if(file!=null)try{File.AppendAllText(file,line+Environment.NewLine,Encoding.UTF8);}catch{file=null;}
        }
    }
    internal string Report {get{lock(this)return String.Join("\r\n",lines);}}
    internal string ShareReport {get{return Regex.Replace(Report,@"\[来源 (?:[0-9]{1,3}\.){3}[0-9]{1,3}\]","[来源已隐藏]");}}
    static string From(IPAddress ip){return "[来源 "+ip+"]  ";}
    internal string Latest {get{lock(this)return lines.LastOrDefault()??"等待分享";}}
    internal string Summary {
        get{lock(this)return "分享后新增且未见离开的连接 "+live.Count+"    ·    其中已确认真人 "+human.Count+"    ·    本图加载已确认 "+loaded.Count;}
    }
    internal void SetRoom(int id){
        lock(this){
            if(room==id)return;
            sessions.Clear();queries.Clear();starts.Clear();room=id;
            if(id>0)Write("已发布 #"+id+"，等待查房");
        }
    }
    internal string Issue(IPAddress ip){
        lock(this){
            var now=DateTime.UtcNow;
            DateTime last;
            if(!queries.TryGetValue(ip,out last)||(now-last).TotalSeconds>30)
                Write(From(ip)+"TCP 查房请求已到达，正在返回资料");
            if(queries.Count>=512)queries.Clear();
            queries[ip]=now;
            if(sessions.Count>=512){
                var old=sessions.OrderBy(x=>x.Value.Stages.Count==0?0:1).ThenBy(x=>x.Value.Last).First();
                sessions.Remove(old.Key);
            }
            string key=Guid.NewGuid().ToString("N");
            sessions[key]=new Ticket{Source=ip};
            return key;
        }
    }
    static readonly Dictionary<string,string> labels=new Dictionary<string,string>{
        {"checked","已核对房间与官方目录"},{"start","正在启用路由"},{"ready","Windows 路由就绪"},
        {"probe","房主收到 UDP 25000 测试包"},{"back","UDP 25000 双向已通"},
        {"unknown","UDP 25000 回包未确认"},{"port","看到游戏端口流量"},
        {"match","BFV 内网规则命中 UDP 25200（发送侧）"},{"join","发起加入"},
        {"ask","请求邀请"},{"reply","收到本房邀请回应，等待游戏接纳"},
        {"failed","邀请失败"},{"lost","游戏断开或返回菜单"},{"error","组件错误"},
        {"wrong","加入目标或回应房号不符"},{"stop","路由停止"},{"abort","路由启动失败"}
    };
    internal bool Stage(IPAddress ip,string key,string stage){
        lock(this){
            Ticket t;
            if(!sessions.TryGetValue(key,out t)||!ip.Equals(t.Source)||!labels.ContainsKey(stage))return false;
            if(t.Stages.Contains(stage))return stage!="probe";
            if(t.Stages.Contains("stop")||t.Stages.Contains("abort"))return false;
            if(stage!="checked"&&stage!="start"&&!t.Stages.Contains("start"))return false;
            if(stage=="back"&&!t.Stages.Contains("probe"))return false;
            if(stage=="start"){
                int count;
                starts.TryGetValue(ip,out count);
                starts[ip]=count+1;
                t.Label="第"+(count+1)+"次连接  ";
            }
            t.Stages.Add(stage);t.Last=DateTime.UtcNow;
            Write(From(ip)+(stage=="checked"?"":t.Label)+labels[stage]);return true;
        }
    }
    internal bool Http(IPAddress peer,string request){
        var m=Regex.Match(request,@"\AGET /stage/([a-f0-9]{32})/([a-z]{3,8}) HTTP/1\.[01]\r\n");
        return m.Success&&m.Groups[2].Value!="probe"&&Stage(peer,m.Groups[1].Value,m.Groups[2].Value);
    }
    internal void Listen(UdpClient socket,Func<bool> published){
        while(true)try{
            IPEndPoint peer=null;
            var data=socket.Receive(ref peer);
            if(data.Length!=36||!published())continue;
            var msg=Encoding.ASCII.GetString(data);
            if(!msg.StartsWith("L24?")||!Stage(peer.Address,msg.Substring(4),"probe"))continue;
            data[3]=(byte)'!';socket.Send(data,data.Length,peer);
        }catch(ObjectDisposedException){return;}catch(SocketException){if(socket.Client==null)return;Thread.Sleep(100);}
    }

    // Session is rebuilt from the current log on every poll. Keep the previous prefix.
    int cursor;
    string anchor;
    bool initialized;
    readonly Dictionary<string,string> live=new Dictionary<string,string>();
    readonly HashSet<string> human=new HashSet<string>(),loaded=new HashSet<string>();
    void ResetPlayers(){live.Clear();human.Clear();loaded.Clear();}
    internal void Observe(Session s){
        lock(this){
            var events=s.GameEvents;
            if(!initialized||cursor>events.Count||(cursor>0&&events[cursor-1]!=anchor)){
                ResetPlayers();cursor=events.Count;initialized=true;
                anchor=cursor==0?null:events[cursor-1];
                return;
            }
            while(cursor<events.Count){
                anchor=events[cursor++];
                string ts=anchor.Substring(0,8),kind=anchor.Substring(8,1),name=anchor.Substring(9);
                if(kind=="R"){ResetPlayers();continue;}
                if(kind=="M"){loaded.Clear();Write("游戏 "+ts+"  回合结束，等待新地图");continue;}
                string who;
                if(!live.TryGetValue(name,out who)){
                    if(kind!="C"&&kind!="H")continue;
                    live[name]=who="玩家 "+(++player);
                }
                string action=kind=="C"?"服务器接纳连接":kind=="H"?"已确认真人加入":
                    kind=="L"?"已加载地图":kind=="S"?"已出现首个士兵":"已离开";
                Write("游戏 "+ts+"  "+who+"  "+action);
                if(kind=="H"||kind=="S")human.Add(name);
                if(kind=="L"||kind=="S")loaded.Add(name);
                if(kind=="D"){live.Remove(name);human.Remove(name);loaded.Remove(name);}
            }
        }
    }
}

internal sealed class Reporter {
    readonly string key;
    readonly IPAddress source,host;
    readonly int port;
    readonly HashSet<string> sent=new HashSet<string>();
    internal Task Pending=Task.FromResult(0);
    internal Reporter(MatchPlan plan,int web=Discovery.Port){
        key=plan.TraceKey;source=plan.Card.IP;host=IPAddress.Parse(plan.HostIP);port=web;
    }
    internal bool Post(string stage){
        try{
            var req=(HttpWebRequest)WebRequest.Create("http://"+host+":"+port+"/stage/"+key+"/"+stage);
            req.Proxy=null;req.AllowAutoRedirect=false;req.KeepAlive=false;req.Timeout=1200;req.ReadWriteTimeout=1200;
            req.ServicePoint.BindIPEndPointDelegate=delegate(ServicePoint p,IPEndPoint ep,int retry){
                if(retry>0)throw new IOException();
                return new IPEndPoint(source,0);
            };
            using(var res=(HttpWebResponse)req.GetResponse())return res.StatusCode==HttpStatusCode.NoContent;
        }catch(WebException e){if(e.Response!=null)e.Response.Close();return false;}catch{return false;}
    }
    bool Probe(){
        try{
            using(var socket=new UdpClient(new IPEndPoint(source,0))){
                socket.Client.ReceiveTimeout=1200;socket.Connect(host,port);
                var bytes=Encoding.ASCII.GetBytes("L24?"+key);
                socket.Send(bytes,bytes.Length);IPEndPoint ep=null;
                return Encoding.ASCII.GetString(socket.Receive(ref ep))=="L24!"+key;
            }
        }catch{return false;}
    }
    internal void Send(string stage){
        if(key==null||!Regex.IsMatch(key,@"\A[a-f0-9]{32}\z")||!sent.Add(stage))return;
        Pending=Pending.ContinueWith(delegate(Task previous){
            if(!Post(stage)&&!Post(stage))return;
            if(stage=="ready")Post(Probe()?"back":"unknown");
        },TaskScheduler.Default);
    }
    internal void Sample(Engine e,Session s,MatchPlan plan,string before){
        if(e.SeenPort)Send("port");
        if(e.Matched)Send("match");
        if(e.Problem!="")Send("error");
        if(s.JoinCount==0||s.AttemptStamp==before)return;
        if(s.JoinDestination!=plan.GameIP+":"+plan.Port||s.ReplyRoom!=0&&s.ReplyRoom!=plan.Id){Send("wrong");return;}
        Send("join");
        if(s.Asked)Send("ask");
        if(s.ReplyRoom==plan.Id)Send("reply");
        if(s.InviteFailed)Send("failed");
        if(s.Disconnected)Send("lost");
    }
}
}
