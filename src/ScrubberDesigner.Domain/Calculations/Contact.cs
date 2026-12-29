using System.Globalization;
using ScrubberDesigner.Domain.Models;
namespace ScrubberDesigner.Domain.Calculations;
public static class Contact {
 public static Func<double,double> Inverse(string table,double slope){
 if(string.IsNullOrWhiteSpace(table)){
 if(!double.IsFinite(slope)||slope<=0)throw new ArgumentException("Positive equilibrium slope required.");
 return y=>y/slope;}
 var rows=table.Split(';',StringSplitOptions.RemoveEmptyEntries).Select(s=>s.Split(',').Select(x=>double.Parse(x,CultureInfo.InvariantCulture)).ToArray()).ToArray();
 if(rows.Length<2||rows.Any(a=>a.Length!=2||a.Any(x=>!(x>=0&&x<1)))||rows.Zip(rows.Skip(1)).Any(p=>p.First[0]>=p.Second[0]||p.First[1]>=p.Second[1])||rows[0].Sum()!=0)throw new ArgumentException("Start at 0,0 and increase both fractions below one.");
 return y=>{for(int i=1;i<rows.Length;i++){
 var a=rows[i-1];var b=rows[i];
 if(y<=b[1])return a[0]+(y-a[1])*(b[0]-a[0])/(b[1]-a[1]);}
 return double.PositiveInfinity;};
 }
 // Shoot from the top using invariant solvent and carrier flows.
 public static ColumnResults Rate(double gas,double liquid,double yin,double xin,int n,Func<double,double> inverse,bool strip){
 if(!(gas>0&&liquid>0&&yin>=0&&yin<1&&xin>=0&&xin<1&&n>=1&&n<=500))throw new ArgumentException("Check contact inputs.");
 double G=gas*(1-yin),L=liquid*(1-xin),feed=gas*yin,total=feed+liquid*xin;
 var r=new ColumnResults{Method="Equilibrium stages",Mode="rating",GasInKmolH=gas,LiquidInKmolH=liquid,YIn=yin,XIn=xin,NStages=n,NStagesActual=n};
 double March(double top,bool save){
 double vapor=top;
 for(int i=1;i<=n;i++){
 if(vapor<0)return -1;
 double y=vapor/(G+vapor),x=inverse(y);
 if(!(x>=0&&x<1))return double.PositiveInfinity;
 vapor=top+L*x/(1-x)-liquid*xin;
 if(save){r.Profile.StageOrZ.Add(i);r.Profile.X.Add(x);r.Profile.Y.Add(y);r.Profile.YEq.Add(y);}
 }
 return vapor-feed;}
 double lo=0,hi=total;
 for(int j=0;j<120;j++){double mid=(lo+hi)/2;if(March(mid,false)>0)hi=mid;else lo=mid;}
 double best=Math.Abs(March(lo,false))<Math.Abs(March(hi,false))?lo:hi;
 double residual=March(best,true);
 if(!double.IsFinite(residual)||Math.Abs(residual)>1e-7*Math.Max(total,1e-12)||r.Profile.X.Count!=n)throw new InvalidOperationException("Stage balance did not converge within table range.");
 r.YOut=r.Profile.Y[0];r.XOut=r.Profile.X[^1];r.GasOutKmolH=G+best;r.LiquidOutKmolH=L/(1-r.XOut);
 r.Recovery=strip?(best-feed)/Math.Max(liquid*xin,1e-30):(feed-best)/Math.Max(feed,1e-30);
 r.Metrics["residual"]=residual;
 return r;
 }
}
