using System;
using System.IO;
using System.Text;
using System.Linq;
using System.Globalization;
using System.Text.RegularExpressions;
using System.Collections;
using System.Collections.Generic;
using System.Web.Script.Serialization;
using System.Net;
using System.Net.Sockets;
using System.Net.NetworkInformation;
using System.Diagnostics;
using System.Runtime.InteropServices;
using Json = System.Collections.Generic.Dictionary<string,object>;

namespace Longa {
internal sealed class Lan {
    public readonly IPAddress IP, Broadcast;
    readonly uint mask;
    public readonly string Label, InterfaceName;
    public Lan(IPAddress ip,IPAddress subnet,string label) {
        IP=ip; mask=UInt(subnet);
        Broadcast=new IPAddress(BitConverter.GetBytes(UInt(IP)|~mask).Reverse().ToArray());
        InterfaceName=label;Label=ip+"  ·  "+label;
    }
    static uint UInt(IPAddress addr) {
        return BitConverter.ToUInt32(addr.GetAddressBytes().Reverse().ToArray(),0);
    }
    public override string ToString() { return Label; }
    public bool Includes(IPAddress other) {
        if(other.AddressFamily!=AddressFamily.InterNetwork) return false;
        uint x=UInt(other);
        return (x&mask)==(UInt(IP)&mask) && (x&~mask)!=0 && (x&~mask)!=~mask;
    }
    public bool Private() {
        uint x=UInt(IP);
        return Includes(IP) && ((x>>24==10 && mask>=0xff000000) ||
            (x>>20==0xac1 && mask>=0xfff00000) || (x>>16==0xc0a8 && mask>=0xffff0000));
    }
    public static List<Lan> Cards() {
        var list = new List<Lan>();
        foreach(var n in NetworkInterface.GetAllNetworkInterfaces().OrderBy(n=>Regex.IsMatch(n.Name+" "+n.Description,"VMware|Virtual|Tailscale|vEthernet|Hyper-V|Wintun",RegexOptions.IgnoreCase)?1:0)) {
            if(n.OperationalStatus!=OperationalStatus.Up || n.NetworkInterfaceType==NetworkInterfaceType.Loopback)continue;
            try {
                foreach(var a in n.GetIPProperties().UnicastAddresses) {
                    if(a.Address.AddressFamily!=AddressFamily.InterNetwork || a.IPv4Mask==null)continue;
                    var l=new Lan(a.Address,a.IPv4Mask,n.Name);
                    if(l.Private()&&n.Name!="LongaBFV") list.Add(l);
                }
            } catch(NetworkInformationException) {}
        }
        return list;
    }
}

internal sealed class Session {
    public int Id;
    public bool Online, Proxy, Recheck;
    public string Failure="";
    bool roundEnded, roundReset, previouslyOnline;
    public int Revision;
    public string Phase="等待房主进图";
    public string Join="暂无加入记录";
    string lastTarget="",reply="";
    string started="",asked="",kind="",result="",eventAt="",left="";
    readonly List<string> attempts=new List<string>();
    public string Attempts {get{return string.Join(Environment.NewLine,attempts.ToArray());}}
    static readonly Regex Asking=new Regex(@"^Rendezvous V2: asking for the encryption key of ((?:\d{1,3}\.){3}\d{1,3}:\d{1,5})\b");
    static readonly Regex Wsa=new Regex(@"\bWSA\s+(\d{4,5})\b");
    static readonly Regex Method=new Regex(@"\(type (\d{1,2})\b");
    void Track(){
        if(lastTarget.Length==0||attempts.Count==0)return;
        string ip=lastTarget.Split(':')[0]; IPAddress address;
        if(!IPAddress.TryParse(ip,out address))return;
        var bytes=address.GetAddressBytes();
        bool local=bytes[0]==10||(bytes[0]==192&&bytes[1]==168)||(bytes[0]==172&&bytes[1]>=16&&bytes[1]<32);
        string dest=local?"私网 "+lastTarget.Trim():"其他地址（已隐藏）:"+lastTarget.Split(':')[1].Trim();
        string line=started+"  "+dest+"  "+kind;
        if(asked!="")line+="\r\n    "+asked+"  请求邀请";
        if(result!="")line+="\r\n    "+eventAt+"  "+result;
        if(left!="")line+="\r\n    "+left;
        attempts[attempts.Count-1]=line;
    }
    public int Players;
    public int JoinCount,ReplyRoom;
    public string JoinDestination="";
    public string AttemptStamp { get{return JoinCount==0?"":started+"|"+JoinCount+"|"+JoinDestination;} }
    public bool Disconnected,InviteFailed;
    public string Last=""; 
    public static readonly string Root=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData),"TONGA");
    static readonly Regex IdRow=new Regex(@"^Rendezvous V2: server authenticated.*\(server id (\d{1,10})\)");
    static readonly Regex JoinRow=new Regex(@"^Launcher: join ((?:\d{1,3}\.){3}\d{1,3}):(\d{1,5})\b");
    static readonly Regex Replied=new Regex(@"^Rendezvous V2: key received for ((?:\d{1,3}\.){3}\d{1,3}:\d{1,5}) \(server id (\d{1,10})\)");
    static readonly Regex LogLine=new Regex(@"^\[(\d\d:\d\d:\d\d)\] \[\w+\] (.+)$");
    void End(string phase) {
        Revision++; Online=false; Id=0; Players=0; Proxy=false; Phase=phase;Failure="";
        roundEnded=roundReset=previouslyOnline=Recheck=false;
    }
    public void Feed(string line) {
        Match m=LogLine.Match(line);
        if(!m.Success)return;
        string ts=m.Groups[1].Value,s=m.Groups[2].Value;
        Match r=IdRow.Match(s), j=JoinRow.Match(s);
        if(s.StartsWith("Remote control is listening")) { End("游戏已启动，等待主持"); Join="等待加入";lastTarget=reply=JoinDestination="";JoinCount=ReplyRoom=0;Disconnected=InviteFailed=false;attempts.Clear(); }
        else if(s.StartsWith("ScriptManager: modlist.txt found") && s.EndsWith("[client]")) {
            End("等待本局主持注册");
        }
        else if(s.StartsWith("[Tonga-Bots] loaded")) {
            // Authentication can finish before the plugin loads. A new client load already cleared the old room.
            if(Id==0)Phase="插件已加载，等待注册";
        }
        else if(s.StartsWith("Proxy active:")){Proxy=true;Failure="";}
        else if(s.StartsWith("Proxy registration timed out")||s.StartsWith("No proxy answered")||
                s.StartsWith("Requested proxy could not be activated")||s.StartsWith("Proxy catalog is empty")||
                s.StartsWith("Could not fetch proxy catalog")){
            End("代理未能激活，请结束本局后重新主持");Failure=Phase;
        }
        else if(r.Success) {
            Revision++;roundEnded=roundReset=previouslyOnline=Recheck=false;
            if(!int.TryParse(r.Groups[1].Value,out Id))Id=0; Online=false; Phase="已取得房号，等待上线";Failure="";
        }
        else if(s.StartsWith("Server is online.")) {
            if(Id>0&&!roundEnded){ Online=previouslyOnline=true;Recheck=false;Phase="房间已上线"; }
            else if(Id<=0)Phase=Failure!=""?Failure:"本局未取得有效房号，请核对官方注册结果或重新主持";
        }
        else if(s.StartsWith("Server: round over")) {
            Revision++;roundEnded=true;roundReset=Recheck=Online=false;Players=0;Phase="回合结束，等待下张图";
        } else if(s.StartsWith("Server: round reset")&&roundEnded) {
            roundReset=true;Phase="等待下一回合加载完成";
        } else if(s.StartsWith("Server: player ")&&s.Contains(" has loaded the level")&&roundReset&&previouslyOnline&&Id>0) {
            Revision++;roundEnded=roundReset=false;Recheck=true;Phase="新回合已加载，重新核对房间";
        } else if(s.StartsWith("Server connection failed (transport:")&&Id>0&&previouslyOnline&&!roundEnded) {
            Revision++;Online=false;Recheck=true;Phase="传输中断，重新核对本局";
        }
        else if(s.StartsWith("Server connection failed")||s.Contains("server socket startup aborted")) {
            Revision++;Online=Recheck=false;previouslyOnline=false;Phase="TONGA 报告联机失败，已暂停";
            if(s.Contains("AUTH_RESPONSE_INVALID")||s.Contains("RENDEZVOUS_HANDSHAKE")||s.Contains("socket startup aborted")){
                Id=0;Failure=s.Contains("socket startup aborted")?"代理未激活，游戏通信启动中止":"房主注册失败，请结束本局后重新主持";Phase=Failure;
            }
        } else if(s.StartsWith("Client: left the game") || s.StartsWith("[Tonga-Bots] last human left")) {
            if(s.StartsWith("Client:")){
                Join=ts+"  "+lastTarget+reply+(s.Contains("lost the connection")?"游戏连接中断":"已回到菜单");
                Disconnected=JoinCount>0;left=ts+"  "+(s.Contains("lost the connection")?"丢失连接":"回到菜单");Track();
                lastTarget=reply="";
            }
            End("已离开或回合结束，等待下一局");
        } else if(j.Success) {
            End("当前正在加入他人的房间");
            lastTarget=j.Groups[1].Value+":"+j.Groups[2].Value+"  ";reply="";
            JoinCount++;ReplyRoom=0;JoinDestination=lastTarget.Trim();Disconnected=InviteFailed=false;
            started=ts;asked=result=eventAt=left="";
            var mode=Method.Match(s);kind=mode.Success?"type "+mode.Groups[1].Value:"";
            attempts.Add("");if(attempts.Count>5)attempts.RemoveAt(0);Track();
            Join=ts+"  加入目标 "+lastTarget+kind;
        } else if(s.StartsWith("Rendezvous V2: asking for the encryption key of ")) {
            var ask=Asking.Match(s);
            if(lastTarget!=""&&ask.Success&&ask.Groups[1].Value==lastTarget.Trim()) {
                asked=ts; Track();Join=ts+"  "+lastTarget+"正在请求邀请";
            }
        } else if(s.StartsWith("Rendezvous V2: key received for ")) {
            var info=Replied.Match(s);
            if(info.Success&&info.Groups[1].Value==lastTarget.Trim()) {
                int.TryParse(info.Groups[2].Value,out ReplyRoom);
                reply="官方回应 #"+info.Groups[2].Value+"  ";
                eventAt=ts;result="key received  #"+info.Groups[2].Value+"  尚未确认进图";Track();
                Join=ts+"  "+lastTarget+reply+"待确认进图";
            }
        } else if(s.StartsWith("Rendezvous V2: invalid invite")||s.StartsWith("Rendezvous V2: join handshake failed")||s.StartsWith("Rendezvous V2: malformed invite")){
            if(lastTarget=="")return;InviteFailed=true;
            eventAt=ts;
            if(s.StartsWith("Rendezvous V2: malformed invite")){
                result="malformed invite response  邀请回应格式异常";reply="邀请回应格式异常  ";
            }else if(s.StartsWith("Rendezvous V2: invalid invite")){
                result="invalid invite response  邀请回应无效";reply="邀请回应无效  ";
            }else{
                var code=Wsa.Match(s);string suffix=code.Success?" WSA "+code.Groups[1].Value:"";
                reply=(suffix==" WSA 10060"?"握手超时":"握手失败")+suffix+"  ";
                result="join handshake failed  "+reply.Trim();
            }
            Track();Join=ts+"  "+lastTarget+reply;
        }
        else if(s.StartsWith("[Tonga-Bots] human ") && s.Contains(" joining (team "))Players++;
        else return;
        Last=ts;
    }
    public static Session Load(string path) {
        var result=new Session();
        using(var f=new FileStream(path, FileMode.Open,FileAccess.Read,FileShare.ReadWrite|FileShare.Delete)) {
            f.Position=Math.Max(0,f.Length-8388608);
            using(var reader=new StreamReader(f,Encoding.UTF8)) {
                for(string line;(line=reader.ReadLine())!=null;) {
                    if(line.Length<=2048)result.Feed(line);
                }
            }
        }
        return result;
    }
    public static Session Current() {
        string dir=Path.Combine(Root,"logs");
        if(!Directory.Exists(dir))return new Session();
        var f=new DirectoryInfo(dir).GetFiles("*TONGA.log").OrderByDescending(z=>z.LastWriteTimeUtc).FirstOrDefault();
        return f==null?new Session():Load(f.FullName);
    }
    public static string ConfigName() {
        string path=Path.Combine(Root,"Tonga.cfg");
        if(!File.Exists(path))return "";
        var o=Room.Parse(File.ReadAllText(path,Encoding.UTF8));
        return Room.Text(o,"server_name",120).Trim();
    }
    // Local OS endpoint table only. No network probes.
    [DllImport("iphlpapi.dll")]
    static extern uint GetExtendedUdpTable(IntPtr table,ref int size,bool sort,int af,int tableClass,uint reserved);
    public static int BfvPort(int published,IPAddress local) {
        var ids=new HashSet<int>();
        foreach(var p in Process.GetProcessesByName("bfv"))using(p)ids.Add(p.Id);
        if(ids.Count==0)return 0;
        return OwnedPort(ids,published,local);
    }
    internal static int OwnedPort(HashSet<int> ids,int published,IPAddress local) {
        int n=0;
        GetExtendedUdpTable(IntPtr.Zero,ref n,false,2,1,0);
        if(n<4 || n>16777216)return 0;
        IntPtr mem=Marshal.AllocHGlobal(n);
        int result=0;
        try {
            if(GetExtendedUdpTable(mem,ref n,false,2,1,0)!=0)return 0;
            int rows=Marshal.ReadInt32(mem);
            for(int i=0;i<rows && i<(n-4)/12;i++) {
                int offset=4+i*12;
                if(!ids.Contains(Marshal.ReadInt32(mem,offset+8)))continue;
                var ip=new IPAddress(BitConverter.GetBytes(Marshal.ReadInt32(mem,offset)));
                if(!ip.Equals(IPAddress.Any)&&!ip.Equals(local))continue;
                int port=Marshal.ReadByte(mem,offset+4)*256+Marshal.ReadByte(mem,offset+5);
                if(port==published)return port;
                if(port==25200)result=port;
            }
        } finally { Marshal.FreeHGlobal(mem); }
        return result;
    }
}
internal static class Room {
    const string Api="https://api.marne.io/v2/games/bfv/servers/";
    public static Json Parse(string value) {
        // JavaScriptSerializer should never be given type hints from the network.
        if (value.IndexOf("__type",StringComparison.OrdinalIgnoreCase)>=0)throw new InvalidDataException("不支持的字段");
        var o=new JavaScriptSerializer{MaxJsonLength=1048576,RecursionLimit=18}.DeserializeObject(value) as Json;
        if(o==null)throw new InvalidDataException("无效的房间资料");
        return o;
    }
    public static string Encode(object value) {return new JavaScriptSerializer().Serialize(value);}
    public static object Val(Json o,string key) { object v; return o!=null && o.TryGetValue(key,out v)? v:null; }
    public static string Text(Json o,string key,int limit) {
        string s=Val(o,key) as string ?? "";
        if(s.Length>limit || s.Any(Char.IsControl))throw new InvalidDataException("字段无效 "+key);
        return s;
    }
    public static int Int(Json o,string key,int min,int max) {
        object x=Val(o,key);
        if(!(x is int) || (int)x<min || (int)x>max) throw new InvalidDataException("数值无效 "+key);
        return (int)x;
    }
    public static bool Flag(Json o,string k) {
        if(!(Val(o,k) is bool))throw new InvalidDataException("缺少房间标志 "+k);
        return (bool)o[k];
    }
    public static Json Download(int id) {
        if(id<=0)throw new ArgumentException("无房号");
        return Request(Api+id.ToString(CultureInfo.InvariantCulture));
    }
    public static Json Request(string url) {
        try { return WindowsRequest(url); }
        catch(WebException ex) {
            if(ex.Response!=null) { ex.Response.Close();throw; }
            if(ex.Status!=WebExceptionStatus.SecureChannelFailure && ex.Status!=WebExceptionStatus.ReceiveFailure &&
                ex.Status!=WebExceptionStatus.SendFailure)throw;
            return FetchDirectory(url);
        }
    }
    // The fallback uses the same pinned program as the LAN engine, with no TUN configuration.
    internal static Json FetchDirectory(string url) {
        if(!Regex.IsMatch(url,@"\Ahttps://api\.marne\.io/v2/games/bfv/servers(?:/[1-9][0-9]{0,9}|\?page=1&pageSize=10)\z"))
            throw new InvalidDataException("房间查询地址无效。");
        var start=new ProcessStartInfo(Engine.FileName,"tools fetch -c stdin --disable-color \""+url+"\""){
            WorkingDirectory=Path.GetDirectoryName(Engine.FileName),UseShellExecute=false,CreateNoWindow=true,
            RedirectStandardInput=true,RedirectStandardOutput=true,RedirectStandardError=true,StandardOutputEncoding=Encoding.UTF8
        };
        using(var file=Engine.Verified())
        using(var p=Process.Start(start)){
            var cfg=Encoding.UTF8.GetBytes("{\"log\":{\"disabled\":true},\"outbounds\":[{\"type\":\"direct\",\"tag\":\"directory\"}]}");
            p.StandardInput.BaseStream.Write(cfg,0,cfg.Length);p.StandardInput.Close();
            var buf=new char[1048577];
            var result=System.Threading.Tasks.Task.Run(()=>p.StandardOutput.ReadBlock(buf,0,buf.Length));
            var errors=p.StandardError.ReadToEndAsync();
            if(!p.WaitForExit(10000)){
                try{p.Kill();}catch(InvalidOperationException){}
                throw new WebException("官方房间目录超时");
            }
            if(p.ExitCode!=0||!result.Wait(1000)||!errors.Wait(1000)||result.Result<1||result.Result==buf.Length)
                throw new WebException("房间目录暂时不可用");
            var body=Parse(new string(buf,0,result.Result));
            if(Val(body,"data")==null)throw new WebException("查不到该房间");
            return body;
        }
    }
    static Json WindowsRequest(string url) {
        ServicePointManager.SecurityProtocol=SecurityProtocolType.Tls12;
        var req=(HttpWebRequest)WebRequest.Create(url);
        req.UserAgent="LongaBFV/0.2.1";req.Accept="application/json";req.AllowAutoRedirect=false;
        req.Timeout=6000;req.ReadWriteTimeout=6000;
        req.Headers["Cache-Control"]="no-cache";
        using(var res=(HttpWebResponse)req.GetResponse()) {
            if(res.StatusCode!=HttpStatusCode.OK)throw new InvalidDataException("未获取房间信息");
            using(var sr=new StreamReader(res.GetResponseStream(),Encoding.UTF8)) {
                var buf=new char[1048577];int n=sr.ReadBlock(buf,0,buf.Length);
                if(n==buf.Length)throw new InvalidDataException("房间信息过长");
                return Parse(new string(buf,0,n));
            }
        }
    }
    // Allow-list only the fields needed by the LAN browser. Never forward a full API response.
    public static Json Build(Json response,int id,string expected,IPAddress ip,int port) {
        Json src=Val(response,"data") as Json;
        string name=Text(src,"name",120);
        if(id<=0||Int(src,"id",1,int.MaxValue)!=id || Text(src,"game",16).ToLowerInvariant()!="bfv")
            throw new InvalidDataException("房号或游戏不匹配");
        if(name.Trim().Length==0 || name.Trim()!=expected.Trim()) throw new InvalidDataException("房间名称与本机不符，已暂停");
        if(Flag(src,"isproxied"))throw new InvalidDataException("本局启用了中继，请关闭代理后重新主持");
        int udp=Int(src,"port",1,65535);
        Support.Require(udp==MatchPlan.GamePort,"当前游戏端口不适用此版本。");
        string map=Text(src,"mapName",240),mode=Text(src,"gameMode",64);
        Support.Require(map!=""&&mode!=""&&map!="0"&&mode!="0","官方房间资料正在更新，稍后自动核对。");
        string registered=Text(src,"ipAddress",16);
        Support.Require(Support.Public(registered),"官方目录未返回有效公网 IPv4。");
        return new Json {
            {"version",MatchPlan.Version},{"game","bfv"},{"name",name},{"id",id},{"ipAddress",ip.ToString()},
            {"webServer",ip+":"+port},{"port",udp},{"mapName",map},{"gameMode",mode},{"password",Flag(src,"password")},
            {"maxPlayers",Int(src,"maxPlayers",1,256)},{"binding",MatchPlan.RoomBinding(registered,id,udp)}
        };
    }
}
}
