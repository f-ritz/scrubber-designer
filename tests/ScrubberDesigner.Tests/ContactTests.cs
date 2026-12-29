using ScrubberDesigner.Domain.Calculations;
namespace ScrubberDesigner.Tests;
public class ContactTests {
 [Fact] public void Table(){
 var x=Contact.Inverse("0,0;0.2,0.4;0.4,0.7",0);
 Assert.Equal(.1,x(.2),9);
 Assert.Throws<ArgumentException>(()=>Contact.Inverse("0,0;0.3,0.2;0.2,0.3",0));}
 [Fact] public void Wankat123(){
 var L=1.5*.092*(87.6/.1-1);
 double Recovery(int n)=>Contact.Rate(1,L,.1,0,n,Contact.Inverse("",87.6),false).Recovery;
 Assert.True(Recovery(4)<.92 && Recovery(5)>=.92);}
}
