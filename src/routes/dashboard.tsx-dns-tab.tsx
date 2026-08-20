
function DNSStatusTab() {
  const { data, isLoading, refetch, isRefetching } = useQuery({
    queryKey: ['dns-status'],
    queryFn: () => getDnsStatus({ domain: 'totomimi.com' }),
    refetchInterval: 60000 // Refresh every minute
  });

  return (
    <div className="space-y-8">
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-3xl font-black">DNS & SSL Status</h2>
          <p className="text-sm font-bold text-muted-foreground mt-1 tracking-tight">REAL-TIME PROPAGATION & SECURITY CHECK</p>
        </div>
        <button 
          onClick={() => refetch()}
          disabled={isLoading || isRefetching}
          className="flex items-center gap-2 px-6 py-2 bg-primary text-white rounded-xl font-black text-sm shadow-xl shadow-primary/20 hover:scale-[1.02] active:scale-95 transition-all disabled:opacity-50"
        >
          <RefreshCw size={18} className={isRefetching ? "animate-spin" : ""} />
          Refresh Status
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
        {/* DNS Card */}
        <div className="bg-white p-8 rounded-[2rem] border border-border shadow-sm space-y-6">
          <div className="flex items-center gap-4">
            <div className={`p-3 rounded-2xl ${data?.dns.status === 'Success' ? 'bg-green-100 text-green-600' : 'bg-red-100 text-red-600'}`}>
              <Cloud size={24} />
            </div>
            <div>
              <h3 className="text-xl font-black">DNS Configuration</h3>
              <p className="text-xs font-bold text-muted-foreground uppercase tracking-widest">A-Records for totomimi.com</p>
            </div>
          </div>

          <div className="space-y-4">
            {isLoading ? (
              <div className="animate-pulse space-y-2">
                <div className="h-10 bg-muted rounded-xl w-full" />
                <div className="h-10 bg-muted rounded-xl w-3/4" />
              </div>
            ) : data?.dns.records.length > 0 ? (
              data.dns.records.map((record: any, idx: number) => (
                <div key={idx} className="flex items-center justify-between p-4 bg-muted/30 rounded-2xl border border-border/50">
                  <div className="flex flex-col">
                    <span className="text-[10px] font-black uppercase text-muted-foreground">IPv4 Address</span>
                    <span className="font-mono font-bold text-lg">{record.data}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    {record.data === '35.154.47.136' ? (
                      <span className="px-3 py-1 bg-green-100 text-green-700 rounded-lg text-[10px] font-black uppercase">Correct IP</span>
                    ) : (
                      <span className="px-3 py-1 bg-orange-100 text-orange-700 rounded-lg text-[10px] font-black uppercase">Parking IP?</span>
                    )}
                    <CheckCircle2 size={20} className={record.data === '35.154.47.136' ? "text-green-500" : "text-orange-500"} />
                  </div>
                </div>
              ))
            ) : (
              <div className="p-4 bg-red-50 rounded-2xl border border-red-100 flex items-center gap-3">
                <AlertCircle size={20} className="text-red-600" />
                <p className="text-xs font-bold text-red-700">No A-records found. Check your DNS settings at GoDaddy.</p>
              </div>
            )}
          </div>

          <div className="p-4 bg-blue-50 rounded-2xl border border-blue-100">
            <p className="text-[10px] font-bold text-blue-700 leading-relaxed uppercase tracking-wider">
              TARGET IP: 35.154.47.136 (AWS LIGHTSAIL)
            </p>
          </div>
        </div>

        {/* SSL Card */}
        <div className="bg-white p-8 rounded-[2rem] border border-border shadow-sm space-y-6">
          <div className="flex items-center gap-4">
            <div className={`p-3 rounded-2xl ${data?.ssl.valid ? 'bg-green-100 text-green-600' : 'bg-red-100 text-red-600'}`}>
              <Shield size={24} />
            </div>
            <div>
              <h3 className="text-xl font-black">SSL Certificate</h3>
              <p className="text-xs font-bold text-muted-foreground uppercase tracking-widest">HTTPS Encryption Status</p>
            </div>
          </div>

          <div className="space-y-4">
            {isLoading ? (
              <div className="animate-pulse space-y-2">
                <div className="h-20 bg-muted rounded-xl w-full" />
              </div>
            ) : data?.ssl.valid ? (
              <div className="p-6 bg-green-50 rounded-[1.5rem] border border-green-200 space-y-4">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 bg-green-500 rounded-full flex items-center justify-center text-white">
                    <LockKeyhole size={20} />
                  </div>
                  <div>
                    <h4 className="font-black text-green-800">Connection is Secure</h4>
                    <p className="text-[10px] font-bold text-green-600 uppercase">SSL Certificate Valid & Active</p>
                  </div>
                </div>
                <p className="text-xs font-medium text-green-700">
                  Your domain is successfully serving traffic over HTTPS. Search engines and users can safely access the site.
                </p>
              </div>
            ) : (
              <div className="p-6 bg-red-50 rounded-[1.5rem] border border-red-200 space-y-4">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 bg-red-500 rounded-full flex items-center justify-center text-white">
                    <AlertCircle size={20} />
                  </div>
                  <div>
                    <h4 className="font-black text-red-800">SSL Certificate Error</h4>
                    <p className="text-[10px] font-bold text-red-600 uppercase">Verification Failed</p>
                  </div>
                </div>
                <div className="bg-white/50 p-3 rounded-xl border border-red-200">
                  <p className="text-[10px] font-mono font-bold text-red-900 break-all">{data?.ssl.error || 'Connection refused or certificate mismatch'}</p>
                </div>
                <p className="text-xs font-medium text-red-700">
                  This usually happens when DNS hasn't propagated or Certbot hasn't finished the challenge.
                </p>
              </div>
            )}
          </div>

          <div className="mt-6 flex items-center justify-between text-[10px] font-black text-muted-foreground uppercase tracking-widest">
            <span>Last Check</span>
            <span>{data?.timestamp ? new Date(data.timestamp).toLocaleTimeString() : 'N/A'}</span>
          </div>
        </div>
      </div>

      <div className="bg-accent/5 p-6 rounded-3xl border border-accent/20">
        <h4 className="font-black text-accent text-sm mb-2">Pro-Tip for GoDaddy Users</h4>
        <p className="text-xs font-bold text-accent/70 leading-relaxed">
          If DNS is still pointing to the parking IP, ensure you have removed the "Parked" setting in GoDaddy. 
          Propagation can take up to 48 hours, but usually updates within 30 minutes if TTL is set to 600 seconds.
        </p>
      </div>
    </div>
  );
}
