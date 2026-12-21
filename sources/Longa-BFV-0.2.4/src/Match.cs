using System;
using System.IO;
using System.Linq;
using System.Net;
using System.Net.Sockets;
using System.Net.NetworkInformation;
using System.Globalization;
using System.Diagnostics;
using System.Security.Principal;
using System.Security.Cryptography;
using System.Runtime.InteropServices;
using System.Text.RegularExpressions;
using Json=System.Collections.Generic.Dictionary<string,object>;
namespace Longa {
internal static class Support {
    public static bool IsAdmin() {
        using(var id=WindowsIdentity.GetCurrent())return new WindowsPrincipal(id).IsInRole(WindowsBuiltInRole.Administrator);
    }
    public static string FileHash(string p){
        using(var f=File.OpenRead(p))return Hash(f);
    }
    public static string Hash(Stream f){
        using(var sha=SHA256.Create())return BitConverter.ToString(sha.ComputeHash(f)).Replace("-","").ToLowerInvariant();
    }
    public static bool Running(){
        var games=Process.GetProcessesByName("bfv");
        foreach(var g in games)g.Dispose();
        return games.Length!=0;
    }
    public static bool Public(string a) {
        IPAddress ip;
        if(!IPAddress.TryParse(a,out ip)||ip.AddressFamily!=AddressFamily.InterNetwork||ip.ToString()!=a)return false;
        var x=ip.GetAddressBytes();int f=x[0],s=x[1],t=x[2];
        return !(f==0||f==10||f==127||f>=224||f==100&&(s>=64&&s<=127)||f==169&&s==254||
            f==172&&(s>=16&&s<32)||f==192&&(s==168||s==0&&(t==0||t==2)||s==88&&t==99)||
            f==198&&(s==18||s==19||s==51&&t==100)||f==203&&s==0&&t==113);
    }
    [DllImport("iphlpapi.dll")] static extern uint GetBestInterface(uint destination,out uint index);
    public static uint Best(string address){
        uint i;return GetBestInterface(BitConverter.ToUInt32(IPAddress.Parse(address).GetAddressBytes(),0),out i)==0?i:0;
    }
    public static uint InterfaceIndex(string name){
        foreach(var n in NetworkInterface.GetAllNetworkInterfaces())if(n.Name==name&&n.Supports(NetworkInterfaceComponent.IPv4))
            return (uint)n.GetIPProperties().GetIPv4Properties().Index;
        return 0;
    }
    public static void Require(bool yes,string reason){if(!yes)throw new InvalidDataException(reason);}
    internal static bool RouteMatches(uint selected,uint actual){return selected!=0&&selected==actual;}
    public static void VerifySource(Lan card,string target) {
        Require(card!=null&&card.Private(),"请选择已连接的私有 IPv4 网卡。");
        uint selected=InterfaceIndex(card.InterfaceName);
        Require(NetworkInterface.GetAllNetworkInterfaces().Any(n=>n.Name==card.InterfaceName&&n.OperationalStatus==OperationalStatus.Up&&
            n.GetIPProperties().UnicastAddresses.Any(a=>a.Address.Equals(card.IP))),"所选网卡或 IP 已变化，请刷新网卡。");
        Require(RouteMatches(selected,Best(target)),"房主地址的实际出站网卡不匹配，请重新选择。程序不会创建跨子网路由。");
    }
}
internal sealed class MatchPlan {
    internal string GameIP,HostIP,Title,Map,Mode;
    internal int Id,Port;
    internal Lan Card;
    public const int GamePort=25200;
    public const string Tunnel="LongaBFV";
    public const string Prefix="198.19.248.1/30";
    public const string Version="Longa-LAN/2.4";
    // Compare the endpoint published for the same official room on both PCs.
    // No secret is used. This is only a consistency check, not proof of ownership.
    internal static string RoomBinding(string registered,int id,int port) {
        string value=String.Format(CultureInfo.InvariantCulture,"{0}|bfv|{1}|{2}|{3}",Version,id,registered,port);
        using(var input=new MemoryStream(System.Text.Encoding.ASCII.GetBytes(value)))return Support.Hash(input);
    }
    internal static bool SplitShare(string text,out string address,out string number) {
        var m=Regex.Match(text.Trim(),@"\A((?:[0-9]{1,3}\.){3}[0-9]{1,3}(?::25000)?)[ \t]+#([1-9][0-9]{0,9})\z");
        address=m.Groups[1].Value;number=m.Groups[2].Value;
        return m.Success;
    }
    internal string TraceKey;
    public string Invite{get{return "tonga://"+Id.ToString(CultureInfo.InvariantCulture)+"/0";}}
    public static int ParseNumber(string text) {
        var m=Regex.Match(text.Trim(),@"\A(?:#?([1-9][0-9]{0,9})|tonga://([1-9][0-9]{0,9})/0)\z");
        int id;
        if(!m.Success||!int.TryParse(m.Groups[1].Value+m.Groups[2].Value,out id)||id<=0)throw new InvalidDataException("请填房主本局数字房号。");
        return id;
    }
    public static MatchPlan Check(Lan card,string host,int id,Json local,Json remote) {
        string target=GuestRoom.Address(card,host).ToString();
        Support.Require(Room.Text(local,"version",32)==Version,"双方都需要 Longa 0.2.4，不能混用旧版。");
        var official=Room.Val(remote,"data") as Json;
        Support.Require(Room.Int(local,"id",1,int.MaxValue)==id && Room.Int(official,"id",1,int.MaxValue)==id,
            "房号不一致。请重新向房主确认本局编号。");
        Support.Require(!Room.Flag(official,"isproxied"),"请房主关闭中继后重新主持。");
        Support.Require(Room.Text(local,"ipAddress",16)==target&&Room.Text(local,"webServer",32)==target+":25000","查房来源不符。");
        Support.Require(Room.Text(local,"game",16)=="bfv"&&Room.Text(official,"game",16).ToLowerInvariant()=="bfv","仅支持 BFV 房间。");
        string addr=Room.Text(official,"ipAddress",16);
        Support.Require(Support.Public(addr),"官方目录未给出可用的 IPv4 游戏地址。");
        int port=Room.Int(official,"port",1,65535);
        Support.Require(port==GamePort&&Room.Int(local,"port",1,65535)==port,"本版只用于两端均使用游戏 UDP 25200 的对局。");
        Support.Require(Room.Text(local,"binding",64)==RoomBinding(addr,id,port),"双方取得的本局登记地址不同，请等房主更新后再核对。");
        foreach(var key in new[]{"name","mapName","gameMode"}) {
            var val=Room.Text(official,key,240);
            Support.Require(!String.IsNullOrWhiteSpace(val)&&val!="0"&&val==Room.Text(local,key,240),"房间资料仍在更新。请等半分钟后再核对。");
        }
        Support.Require(Room.Flag(local,"password")==Room.Flag(official,"password")&&
            Room.Int(local,"maxPlayers",1,256)==Room.Int(official,"maxPlayers",1,256),"房间设置与目录不符。");
        return new MatchPlan{TraceKey=local.ContainsKey("trace")?local["trace"] as string:null,GameIP=addr,HostIP=target,Port=port,Card=card,Title=(string)official["name"],Id=id,
            Map=((string)official["mapName"]).Split('/').Last(),Mode=(string)official["gameMode"]};
    }
    public static MatchPlan Lookup(Lan card,string host,int id) {
        string ip=GuestRoom.Address(card,host).ToString();
        foreach(var nic in NetworkInterface.GetAllNetworkInterfaces()){
            var props=nic.GetIPProperties();
            Support.Require(!props.UnicastAddresses.Any(a=>a.Address.ToString()==ip)&&!props.GatewayAddresses.Any(a=>a.Address.ToString()==ip),
                "请填写另一台房主电脑的内网 IP，不能选本机或网关。");
        }
        Support.VerifySource(card,ip);
        var local=GuestRoom.Query(card,ip);
        Support.Require(Room.Int(local,"id",1,int.MaxValue)==id,"本机查到的房号与输入不同。请确认本局。");
        var r=Check(card,ip,id,local,Room.Download(id));
        r.VerifyNetwork();return r;
    }
    public void VerifyNetwork() {
        uint selected=Support.InterfaceIndex(Card.InterfaceName);
        Support.VerifySource(Card,HostIP);
        Support.Require(Support.Best(GameIP)==selected,"官方地址已由别的网卡接管。请暂停其他 VPN 或加速器后再试。");
        foreach(var nic in NetworkInterface.GetAllNetworkInterfaces()) {
            Support.Require(nic.Name!=Tunnel,"检测到同名临时网卡，请先关闭上一次 Longa。");
            var prop=nic.GetIPProperties();
            Support.Require(!prop.UnicastAddresses.Any(a=>a.Address.ToString()==GameIP||a.Address.ToString().StartsWith("198.19.248."))&&
                !prop.GatewayAddresses.Any(a=>a.Address.ToString()==GameIP)&& !prop.DnsAddresses.Any(a=>a.ToString()==GameIP),
                "目标与本机网卡、DNS 或网关地址冲突。");
        }
    }
    public bool Same(MatchPlan other) {
        return Id==other.Id&&Title==other.Title&&HostIP==other.HostIP&&GameIP==other.GameIP&&Port==other.Port&&Card.IP.Equals(other.Card.IP)
            &&Map==other.Map&&Mode==other.Mode&&Card.InterfaceName==other.Card.InterfaceName;
    }
    public bool Current() {
        return Consistent(GuestRoom.Query(Card,HostIP));
    }
    internal string StopReason(Session s,string before) {
        if(s.Id>0)return "已开始主持游戏。";
        if(s.JoinCount==0 || s.AttemptStamp==before)return "";
        if(s.JoinDestination!=GameIP+":"+Port)return "加入地址与本局不符。请选择原版官方条目。";
        if(s.ReplyRoom!=0&&s.ReplyRoom!=Id)return "官方回应房号已变化。";
        if(s.InviteFailed)return "官方邀请失败，请先核对本局。";
        if(s.Disconnected)return "游戏已断开或返回菜单。";
        return "";
    }
    internal bool Consistent(Json l) {
        return Room.Text(l,"version",32)==Version&&Room.Text(l,"ipAddress",16)==HostIP&&
            Room.Int(l,"id",1,int.MaxValue)==Id&&Room.Text(l,"name",120)==Title&&Room.Int(l,"port",1,65535)==Port&&
            Room.Text(l,"binding",64)==RoomBinding(GameIP,Id,Port);
    }
    public bool Routed(){
        uint i=Support.InterfaceIndex(Tunnel);
        uint lan=Support.InterfaceIndex(Card.InterfaceName);
        return i!=0&&lan!=0&&Support.Best(GameIP)==i&&Support.Best(HostIP)==lan;
    }
    public string Config() {
        Support.Require(Port==GamePort&&Support.Public(GameIP)&&GuestRoom.Address(Card,HostIP).ToString()==HostIP,"地址或端口条件已改变。");
        string cidr=GameIP+"/32";
        var inbound=new {type="tun",tag="game-in",interface_name=Tunnel,address=new[]{Prefix},auto_route=true,
            route_address=new[]{cidr},stack="gvisor",mtu=1500,strict_route=false,dns_mode="disabled"};
        var game=new {type="direct",tag="game-lan",bind_interface=Card.InterfaceName,inet4_bind_address=Card.IP.ToString()};
        var other=new {type="direct",tag="normal",bind_interface=Card.InterfaceName};
        var udp=new {inbound="game-in",network="udp",process_path_regex=@"(?i)[\\/]bfv\.exe$",ip_cidr=new[]{cidr},port=GamePort,
            action="route",outbound="game-lan",override_address=HostIP,override_port=GamePort,udp_connect=true};
        return Room.Encode(new {log=new {level="info",timestamp=false},inbounds=new[]{inbound},outbounds=new object[]{game,other},
            route=new {rules=new object[]{udp},final="normal"}});
    }
}
}
