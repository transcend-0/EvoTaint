package juliet.bench.cases;
import juliet.bench.BenchMocks;
import testcasesupport.*;

import javax.servlet.http.*;


public class Case_019 
{
    static class Container
    {
        public String containerOne;
    }

    public void entry_alpha(HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        String data;

        
        data = request.getParameter("name");

        Container dataContainer = new Container();
        dataContainer.containerOne = data;
        (new Case_019b()).sinkStep_1(dataContainer , request, response );
    }

    





    
    











    
    public void entry_beta(HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        String data;

        
        data = request.getParameter("name");

        Container dataContainer = new Container();
        dataContainer.containerOne = data;
        (new Case_019b()).sinkStep_2(dataContainer , request, response );
    }

    




    





}
