package juliet.bench.cases;
import juliet.bench.BenchMocks;

import testcasesupport.*;
import java.util.HashMap;

import javax.servlet.http.*;


public class Case_036 
{
    public void entry_beta(HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        String data;

        
        data = request.getParameter("name");

        HashMap<Integer,String> dataHashMap = new HashMap<Integer,String>();
        dataHashMap.put(0, data);
        dataHashMap.put(1, data);
        dataHashMap.put(2, data);
        (new Case_036b()).sinkStep_2(dataHashMap , request, response );
    }

    





    
    













    
    public void entry_alpha(HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        String data;

        
        data = request.getParameter("name");

        HashMap<Integer,String> dataHashMap = new HashMap<Integer,String>();
        dataHashMap.put(0, data);
        dataHashMap.put(1, data);
        dataHashMap.put(2, data);
        (new Case_036b()).sinkStep_1(dataHashMap , request, response );
    }

    




    




}
