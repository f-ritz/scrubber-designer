using ScrubberDesigner.Domain.Models;
namespace ScrubberDesigner.Domain.Calculations;

public record Circuit(ColumnResults Absorber,ColumnResults Stripper,double Lean,double Rich,int Iterations,double Error){
 public static Circuit Solve(double gas,double solute,double solvent,double guess,int stages,Func<double,double> equilibrium,double sweep,int stripStages,double stripSlope){
 if(!(solute>0&&solute<gas&&solvent>0&&guess>=0&&sweep>0&&double.IsFinite(solvent+gas+guess+sweep)))throw new ArgumentException("Check solvent and gas rates.");
 var strip=Contact.Inverse("",stripSlope);
 for(int i=1;i<=500;i++){
 var a=Contact.Rate(gas,solvent+guess,solute/gas,guess/(solvent+guess),stages,equilibrium,false);
 double rich=a.LiquidOutKmolH*a.XOut;
 var b=Contact.Rate(sweep,solvent+rich,0,a.XOut,stripStages,strip,true);
 double next=b.LiquidOutKmolH*b.XOut;
 double error=solute-a.GasOutKmolH*a.YOut-b.GasOutKmolH*b.YOut;
 if(Math.Abs(next-guess)<=1e-8*solute&&Math.Abs(error)<=1e-6*solute)
 return new(a,b,guess,rich,i,error);
 guess=next;
 }
 throw new InvalidOperationException("Solvent recycle failed to close in 500 iterations. Check regeneration and equilibrium.");
 }
}
