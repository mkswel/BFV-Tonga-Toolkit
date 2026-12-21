using System;
using System.Diagnostics;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Threading;
using System.Text;
using System.Linq;
using Json=System.Collections.Generic.Dictionary<string,object>;
namespace Longa {
internal class Tests {
    static int n;
    static void Test(bool ok,string label){
        if(!ok)throw new Exception("FAIL "+label);
        Console.WriteLine("PASS "+label);n++;
    }
    static void Denied(Action act,string label){
        try{act();}catch(InvalidDataException){Test(true,label);return;}throw new Exception("not refused: "+label);
    }
    static void ConfigCheck(string config) {
        using(var verified=Engine.Verified())
        using(var p=Process.Start(new ProcessStartInfo(Engine.FileName,"check -c stdin --disable-color"){
            WorkingDirectory=Path.GetDirectoryName(Engine.FileName),UseShellExecute=false,CreateNoWindow=true,RedirectStandardInput=true,
            RedirectStandardOutput=true,RedirectStandardError=true})){
            var buf=Encoding.UTF8.GetBytes(config);p.StandardInput.BaseStream.Write(buf,0,buf.Length);p.StandardInput.Close();
            var err=p.StandardError.ReadToEndAsync();var output=p.StandardOutput.ReadToEndAsync();
            if(!p.WaitForExit(6000)){p.Kill();throw new Exception("check timeout");}
            Test(p.ExitCode==0,"upstream accepts production TUN config via stdin "+err.Result+output.Result);
        }
    }
    static void Rules(){
        var card=new Lan(IPAddress.Parse("192.168.55.12"),IPAddress.Parse("255.255.255.0"),"Local Test");
        string ip="192.168.55.13";
        var dir=Room.Parse(Room.Encode(new{data=new{ipAddress="93.184.216.34",game="bfv",id=10010,name="Test",maxPlayers=64,port=25200,gameMode="Conquest0",mapName="test",password=false,isproxied=false}}));
        var pub=(Json)dir["data"];pub["players"]=new object[]{"unused"};pub["settings"]=new{unused=true};
        var local=Room.Build(dir,10010,"Test",IPAddress.Parse(ip),Discovery.Port);
        string wire=Room.Encode(local);
        Test(!wire.Contains("unused")&&!wire.Contains("93.184.216.34")&&!wire.Contains("settings")&&!wire.Contains("players"),"minimal room record");
        Test(Discovery.BroadcastPort!=Discovery.Port&&Discovery.BroadcastPort!=42618&&Discovery.Port==25000,"discovery ports separate from TONGA and local directory");
        Test(GuestRoom.Accept(card,IPAddress.Parse(ip),Discovery.Beacon(25000)),"accept subnet beacon");
        Test(!GuestRoom.Accept(card,IPAddress.Parse(ip),Discovery.Beacon(25200))&&!GuestRoom.Accept(card,card.IP,Discovery.Beacon(25000)),"reject false beacon port and self");
        string addr,num;
        Test(MatchPlan.SplitShare(ip+":25000  #10010",out addr,out num)&&num=="10010"&&GuestRoom.Address(card,addr).ToString()==ip,"paste host share line");
        Test(!MatchPlan.SplitShare(ip+":25000  #10010 additional",out addr,out num),"ignore extraneous share content");
        Func<MatchPlan> check=()=>MatchPlan.Check(card,ip,10010,local,dir);
        MatchPlan plan=check();
        Test(plan.Invite=="tonga://10010/0"&&plan.Same(check()),"room match, canonical invitation");
        Test(MatchPlan.ParseNumber("10010")==10010&&MatchPlan.ParseNumber("tonga://10010/0")==10010,"room input");
        Denied(()=>MatchPlan.ParseNumber("tonga://10010/0?x"),"noncanonical invitation");
        Denied(()=>GuestRoom.Address(card,"192.168.55.12"),"self");
        Denied(()=>GuestRoom.Address(card,"192.168.2.104"),"different subnet");
        Denied(()=>GuestRoom.Address(card,"192.168.55.13:25200"),"game port in query field");
        foreach(var ipBad in new[]{"127.0.0.1","10.0.0.2","192.168.55.13","169.254.1.1","0.0.0.0","224.0.0.1","255.255.255.255","::1","198.18.1.1","192.0.2.99","100.64.1.9","host.test","1.1.1.1/0"})
           Test(!Support.Public(ipBad),"reject "+ipBad);
        pub["isproxied"]=true;Denied(()=>check(),"proxy enabled");pub["isproxied"]=false;
        pub["port"]=443;Denied(()=>check(),"public game port mismatch");pub["port"]=25200;
        local["name"]="Other";Denied(()=>check(),"name mismatch");local["name"]="Test";
        local["id"]=10011;Denied(()=>check(),"different room id");local["id"]=10010;
        local["gameMode"]="0";Denied(()=>check(),"pending room mode");local["gameMode"]="Conquest0";
        local["ipAddress"]="192.168.55.14";Denied(()=>check(),"conflicting host address");local["ipAddress"]=ip;
        Test(plan.Consistent(local),"published room still active");
        local["version"]="legacy";Denied(()=>check(),"old protocol version");local["version"]=MatchPlan.Version;
        pub["ipAddress"]="93.184.216.33";Denied(()=>check(),"address changed before start");
        local=Room.Build(dir,10010,"Test",IPAddress.Parse(ip),Discovery.Port);
        Test(!plan.Consistent(local)&&!plan.Same(check()),"re-registered room stops old route");
        pub["ipAddress"]=plan.GameIP;
        pub["isproxied"]=true;Denied(()=>Room.Build(dir,10010,"Test",IPAddress.Parse(ip),Discovery.Port),"avoid publishing proxied game");pub["isproxied"]=false;
        Denied(()=>Room.Build(dir,10010,"Different",IPAddress.Parse(ip),Discovery.Port),"avoid publishing unrelated room");
        TestLogs(plan);
        string cfg=plan.Config();
        var o=Room.Parse(cfg);var inbound=(Json)((object[])o["inbounds"])[0];
        var route=(Json)o["route"];var rules=(object[])route["rules"];var rule=(Json)rules[0];
        var addresses=(object[])inbound["route_address"];
        Test((string)inbound["dns_mode"]=="disabled"&&addresses.Length==1&&(string)addresses[0]==plan.GameIP+"/32"&&!cfg.Contains("/0\""),"single host route and no DNS changes");
        Test(rules.Length==1&&(string)rule["network"]=="udp"&&(int)rule["port"]==25200&&(string)rule["override_address"]==ip&&(int)rule["override_port"]==25200&&(string)route["final"]=="normal","exact UDP rule, unrelated traffic direct");
        Test(!cfg.Contains("password")&&!cfg.Contains("binding")&&!cfg.Contains("Conquest0"),"no raw metadata");
        Test(System.Text.RegularExpressions.Regex.IsMatch(@"C:\Steam\bfv.exe",(string)rule["process_path_regex"])&&!System.Text.RegularExpressions.Regex.IsMatch(@"C:\Steam\mybfv.exe",(string)rule["process_path_regex"]),"game process only");
        ConfigCheck(cfg);
    }
    static void TestLogs(MatchPlan plan){
        var s=new Session();
        Action<string> feed=line=>s.Feed("[01:34:03] [Info] "+line);
        feed("Launcher: join 192.168.55.13:25200 (type 2 - encryption key from a rendezvous invite)");
        feed("Rendezvous V2: malformed invite response");
        Test(s.InviteFailed&&s.JoinCount==1&&plan.StopReason(s,"")!="","private destination incompatible with official invite");
        feed("Client: left the game (lost the connection)");
        var before=s.AttemptStamp;
        Test(s.Disconnected&&plan.StopReason(s,before)=="","ignore previous attempt");
        var ip=plan.GameIP+":25200";
        feed("Launcher: join "+ip+" (type 2 - encryption key from a rendezvous invite)");
        feed("ScriptManager: modlist.txt found, 1 plugin(s) allowed [client]");
        feed("Rendezvous V2: key received for "+ip+" (server id 10010)");
        Test(s.ReplyRoom==plan.Id&&!s.InviteFailed&&plan.StopReason(s,before)=="","official response for this game");
        Test(!s.Attempts.Contains(plan.GameIP)&&s.Attempts.Contains("10010")&&!s.Attempts.Contains("encryption"),"support summary excludes registered public address and raw payloads");
        feed("Client: left the game (lost the connection)");
        Test(s.Disconnected&&plan.StopReason(s,before)!="","disconnect after official reply");
        feed("Launcher: join "+ip+" (type 2)");
        feed("Rendezvous V2: key received for "+ip+" (server id 10011)");
        Test(plan.StopReason(s,before).Contains("房号"),"stop if official reply room changes");
        feed("Launcher: join "+ip+" (type 2)");
        feed("Rendezvous V2: malformed invite response");
        Test(plan.StopReason(s,before).Contains("邀请失败"),"stop on current invite error");
        feed("Remote control is listening on port 11790.");
        Test(!s.Disconnected&&!s.InviteFailed&&s.JoinCount==0&&s.ReplyRoom==0,"new game clears old failure");
        feed("Rendezvous V2: server authenticated - encryption key from the rendezvous (server id 10010)");
        feed("[Tonga-Bots] loaded");
        feed("Server is online.");
        Test(s.Online&&s.Id==10010&&plan.StopReason(s,before)!="","host online after early registration");
        feed("Server: round over");
        Test(!s.Online&&!s.Recheck,"round ended");
        feed("Server: round reset");
        feed("Server: player example has loaded the level");
        Test(s.Recheck&&s.Id==10010,"round resumes with revalidation");
        feed("Client: left the game (back in the menu)");
        Test(!s.Online&&!s.Recheck&&s.Id==0,"host room withdrawn on exit");
    }
    static void Echo(){
        var first=IPAddress.Parse("127.0.0.2");var second=IPAddress.Parse("127.0.0.3");
        using(var sink=new UdpClient(new IPEndPoint(second,0)))
        using(var client=new UdpClient(new IPEndPoint(IPAddress.Loopback,0))){
            sink.Client.ReceiveTimeout=2000;client.Client.ReceiveTimeout=2000;
            int port=((IPEndPoint)sink.Client.LocalEndPoint).Port;
            var owners=new System.Collections.Generic.HashSet<int>{Process.GetCurrentProcess().Id};
            Test(Session.OwnedPort(owners,port,second)==port,"Windows identifies UDP owner on selected address");
            Test(Session.OwnedPort(new System.Collections.Generic.HashSet<int>(),port,second)==0,"Windows ignores socket owned by another process");
            var input=new{type="direct",tag="game-in",listen=first.ToString(),listen_port=port,network="udp"};
            var direct=new{type="direct",tag="game-lan",inet4_bind_address="127.0.0.1"};
            var r=new{inbound="game-in",network="udp",ip_cidr=first+"/32",port=port,process_path_regex=@"(?i)[\\/]LongaTests\.exe$",action="route",outbound="game-lan",override_address=second.ToString(),override_port=port,udp_connect=true};
            var json=Room.Encode(new{log=new{level="info"},inbounds=new[]{input},outbounds=new[]{direct},route=new{rules=new object[]{r,new{action="reject"}}}});
            Engine.LocalTest(json,second+":"+port,first+":"+port,e=>{
                Test(SpinWait.SpinUntil(()=>e.Ready||!e.Alive,5500)&&e.Ready,"child ready in loopback-only mode");
                for(int i=0;i<32;i++){
                    var buf=new byte[16+37*i];new Random(i).NextBytes(buf);
                    client.Send(buf,buf.Length,new IPEndPoint(first,port));
                    IPEndPoint src=null,back=null;var data=sink.Receive(ref src);
                    sink.Send(data,data.Length,src);var ack=client.Receive(ref back);
                    if(!ack.SequenceEqual(buf)||!data.SequenceEqual(buf)||back.Port!=port||!back.Address.Equals(first)||!src.Address.Equals(IPAddress.Loopback))throw new Exception("echo mismatch");
                }
                Test(SpinWait.SpinUntil(()=>e.Matched,1500),"32 round trips between two loopback IPs with same port, original peer restored and process matched");
            });
            using(var next=new UdpClient(new IPEndPoint(first,port)))Test(next.Client.IsBound,"temporary test listener freed");
        }
    }
    static void LanStatus(){
        var nic=new Lan(IPAddress.Loopback,IPAddress.Parse("255.0.0.0"),"test");
        using(var server=new Discovery(nic,0)){
            int p=server.WebPort;
            Denied(()=>GuestRoom.QueryAt(nic.IP,p),"unpublished LAN host");
            var source=Room.Parse(Room.Encode(new{data=new{ipAddress="93.184.216.34",game="bfv",id=10010,name="Test",maxPlayers=64,port=25200,gameMode="Conquest0",mapName="test",password=false,isproxied=false}}));
            var data=Room.Build(source,10010,"Test",nic.IP,p);
            server.Publish(data,4);
            Test((int)GuestRoom.QueryAt(nic.IP,p)["id"]==10010,"LAN room HTTP query on loopback");
            using(var target=new UdpClient(new IPEndPoint(IPAddress.Loopback,0))){
                target.Client.ReceiveTimeout=1500;
                server.SendTo((IPEndPoint)target.Client.LocalEndPoint);
                IPEndPoint sender=null;
                Test(target.Receive(ref sender).SequenceEqual(Discovery.Beacon(p)),"real loopback discovery datagram");
            }
            server.Pause();
            Denied(()=>GuestRoom.QueryAt(nic.IP,p),"withdrawn room");
            data["version"]="old";server.Publish(data,3);
            Denied(()=>GuestRoom.QueryAt(nic.IP,p),"older LAN service rejected");
            data["version"]=MatchPlan.Version;server.Publish(data,0);
            Denied(()=>GuestRoom.QueryAt(nic.IP,p),"expired room");
            var current=new Session{Id=10010,Online=true};
            int bound=MatchPlan.GamePort;
            using(var host=new Host(nic,0,()=>current,id=>source,()=>"Test",(port,address)=>Volatile.Read(ref bound),d=>{throw new SocketException();},40)){
                Test(SpinWait.SpinUntil(()=>host.Status.StartsWith("分享中")&&host.Status.Contains("广播失败"),3000),"manual query remains available on broadcast failure");
                Test((int)GuestRoom.QueryAt(nic.IP,host.QueryPort)["id"]==10010,"host publishes verified room");
                Interlocked.Exchange(ref bound,0);
                Test(SpinWait.SpinUntil(()=>host.Status.Contains("未见 BFV"),3000),"no BFV UDP port stops publication");
                Denied(()=>GuestRoom.QueryAt(nic.IP,host.QueryPort),"room unavailable after socket closes");
            }
        }
        Test(Support.Best("127.0.0.1")!=0,"Windows route lookup");
    }
    static void PublicDirectory(){
        var listing=Room.Request("https://api.marne.io/v2/games/bfv/servers?page=1&pageSize=10");
        var rows=(object[])listing["data"];
        Test(rows!=null,"official BFV public room list readable");
        foreach(Json row in rows.Take(10)){
            if((Room.Val(row,"isproxied") as bool?)==true)continue;
            if((Room.Val(row,"port") as int? ?? 25200)!=25200)continue;
            int id=Room.Int(row,"id",1,int.MaxValue);
            var response=Room.Download(id);var data=(Json)response["data"];
            if(Room.Flag(data,"isproxied")||Room.Int(data,"port",1,65535)!=25200)continue;
            var name=Room.Text(data,"name",120);
            if(String.IsNullOrWhiteSpace(name)||Room.Text(data,"mapName",240)=="0"||Room.Text(data,"gameMode",64)=="0")continue;
            var fake=new Lan(IPAddress.Parse("192.168.55.12"),IPAddress.Parse("255.255.255.0"),"Demo");
            var ip=IPAddress.Parse("192.168.55.13");
            var local=Room.Build(response,id,name,ip,25000);
            var info=MatchPlan.Check(fake,ip.ToString(),id,local,response);
            Test(info.Id==id&&info.Consistent(local),"public BFV room schema accepted end-to-end in memory only");
            return;
        }
        throw new Exception("No suitable room available in sample");
    }
    static void ReplayLocal(){
        int count=0,up=0,down=0;
        foreach(var name in Directory.GetFiles(Path.Combine(Session.Root,"logs"),"*TONGA.log")){
            var s=new Session();
            using(var f=new FileStream(name,FileMode.Open,FileAccess.Read,FileShare.ReadWrite|FileShare.Delete))
            using(var r=new StreamReader(f,Encoding.UTF8)){
                for(string line;(line=r.ReadLine())!=null;){
                    if(line.Length>2048)continue;
                    bool old=s.Online;s.Feed(line);
                    if(s.Online&&!old)up++;
                    if(!s.Online&&old)down++;
                }
            }
            count++;
        }
        Test(count>0&&up>0,"replay files="+count+" online="+up+" offline="+down);
        Test(Session.ConfigName().Trim()!="","host room name readable");
        Test(Session.Current()!=null&&Lan.Cards().Count>0,"current shared log readable and private interfaces available");
    }
    public static int Main(string[] args){
        try{
            if(args.Length==1&&args[0]=="--public-schema"){PublicDirectory();return 0;}
            if(args.Length==1&&args[0]=="--history"){ReplayLocal();return 0;}
            Rules();LanStatus();Echo();Console.WriteLine("PASS total "+n);return 0;
        }
        catch(Exception ex){Console.Error.WriteLine(ex);return 1;}
    }
}
}
