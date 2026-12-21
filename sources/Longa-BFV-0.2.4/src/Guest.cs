using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Net;
using System.Net.Sockets;
using System.Text;
using System.Threading.Tasks;
using System.Windows.Forms;
using Json=System.Collections.Generic.Dictionary<string,object>;

namespace Longa {
// Manual private IPv4 lookup may cross subnets. Broadcast remains local.
internal static class GuestRoom {
    public static IPAddress Address(Lan net,string input) {
        var s=input.Trim();
        string suffix=":"+Discovery.Port;
        if(s.EndsWith(suffix,StringComparison.Ordinal))s=s.Substring(0,s.Length-suffix.Length);
        IPAddress ip;
        if(net==null||!IPAddress.TryParse(s,out ip)||ip.ToString()!=s||!net.Peer(ip))
            throw new InvalidDataException("请填另一台房主的私有 IPv4。支持跨子网，需已有双向路由。查询端口固定为 TCP 25000。");
        return ip;
    }
    public static bool Accept(Lan net,IPAddress sender,byte[] message){
        return net.CanBroadcast&&!sender.Equals(net.IP)&&net.Includes(sender)&&message.SequenceEqual(Discovery.Beacon(Discovery.Port));
    }
    public static UdpClient Listen(int port) {
        var u=new UdpClient(AddressFamily.InterNetwork);
        try{
            u.ExclusiveAddressUse=true;
            u.Client.Bind(new IPEndPoint(IPAddress.Any,port));
            u.Client.Blocking=false;
            return u;
        }catch{u.Close();throw;}
    }
    public static IPAddress Receive(UdpClient u,Lan net) {
        IPEndPoint source=null;
        try{
            for(int i=0;i<16&&u.Client.Poll(0,SelectMode.SelectRead);i++){
                var b=u.Receive(ref source);
                if(Accept(net,source.Address,b))return source.Address;
            }
        }catch(SocketException e){if(e.SocketErrorCode!=SocketError.WouldBlock)throw;}
        return null;
    }
    public static Json Query(Lan net,string address) {
        var ip=Address(net,address);
        Support.VerifySource(net,ip.ToString());
        return QueryAt(ip,Discovery.Port,net.IP);
    }
    internal static Json QueryAt(IPAddress ip,int port,IPAddress source=null) {
        string endpoint=ip+":"+port;
        var req=(HttpWebRequest)WebRequest.Create("http://"+endpoint+"/");
        req.Proxy=null;req.KeepAlive=false;req.AllowAutoRedirect=false;
        req.Timeout=3000;req.ReadWriteTimeout=2500;req.MaximumResponseHeadersLength=8;
        req.UserAgent="LongaBFV/0.2.4";
        if(source!=null)req.ServicePoint.BindIPEndPointDelegate=delegate(ServicePoint point,IPEndPoint remote,int retry){
            if(retry>0)throw new InvalidDataException("无法绑定所选网卡的源地址。请刷新网卡后重试。");
            return new IPEndPoint(source,0);
        };
        try{
            using(var response=(HttpWebResponse)req.GetResponse()){
                if(response.StatusCode!=HttpStatusCode.OK||response.ContentLength<=30||response.ContentLength>131072)
                    throw new InvalidDataException("收到了响应，但与 Longa 的房间格式不符。");
                var data=new byte[(int)response.ContentLength];
                var clock=Stopwatch.StartNew();
                using(var stream=response.GetResponseStream()){
                    for(int pos=0;pos<data.Length;){
                        if(clock.ElapsedMilliseconds>4000)throw new InvalidDataException("房间资料读取超时。");
                        int read=stream.Read(data,pos,data.Length-pos);
                        if(read==0)throw new InvalidDataException("收到的房间资料不完整。");
                        pos+=read;
                    }
                }
                var j=Room.Parse(new UTF8Encoding(false,true).GetString(data));
                j["trace"]=response.Headers["X-Longa-Trace"];
                if(Room.Text(j,"version",32)!=MatchPlan.Version)
                    throw new InvalidDataException("房主的查房服务版本不符，双方都需使用 Longa 0.2.4。");
                if(Room.Text(j,"game",16)!="bfv"||Room.Text(j,"webServer",32)!=endpoint||
                    Room.Text(j,"ipAddress",16)!=ip.ToString()||Room.Text(j,"name",120).Trim()==""||
                    Room.Text(j,"mapName",240)==""||Room.Text(j,"gameMode",64)==""||
                    !System.Text.RegularExpressions.Regex.IsMatch(Room.Text(j,"binding",64),@"\A[a-f0-9]{64}\z"))
                    throw new InvalidDataException("资料与所选 BFV 主机不匹配。请与房主核对地址。");
                Room.Int(j,"id",1,int.MaxValue);Room.Int(j,"port",1,65535);Room.Flag(j,"password");
                Room.Int(j,"maxPlayers",1,256);
                return j;
            }
        } catch(WebException ex) {
            using(var r=ex.Response as HttpWebResponse){
                if(r!=null&&r.StatusCode==HttpStatusCode.ServiceUnavailable)
                    throw new InvalidDataException("已连到房主，尚未发布房间（503）。请等房主显示「分享中」。");
                throw new InvalidDataException("未取得房间资料。私网地址不保证互通，请核对双向路由、房主分享状态及 TCP 25000。");
            }
        }
    }
}
}
