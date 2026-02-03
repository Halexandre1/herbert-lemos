import { motion } from "framer-motion";
import { useInView } from "framer-motion";
import { useRef } from "react";
import { CheckCircle2 } from "lucide-react";

const AboutSection = () => {
  const ref = useRef(null);
  const isInView = useInView(ref, { once: true, margin: "-100px" });

  const highlights = [
    "Mais de 10 anos de experiência no mercado",
    "Atendimento 100% digital e personalizado",
    "Especialista em tecnologia e automação contábil",
    "Compromisso com resultados e transparência",
  ];

  return (
    <section id="sobre" className="section-padding bg-muted/30" ref={ref}>
      <div className="container-custom">
        <div className="grid lg:grid-cols-2 gap-12 lg:gap-20 items-center">
          {/* Photo placeholder */}
          <motion.div
            initial={{ opacity: 0, x: -30 }}
            animate={isInView ? { opacity: 1, x: 0 } : {}}
            transition={{ duration: 0.6 }}
            className="relative"
          >
            <div className="relative">
              {/* Main photo container */}
              <div className="w-64 h-64 md:w-80 md:h-80 mx-auto lg:mx-0 rounded-full bg-gradient-to-br from-primary to-primary/80 overflow-hidden shadow-2xl">
                <div className="w-full h-full bg-primary/20 flex items-center justify-center">
                  <svg
                    className="w-32 h-32 text-primary-foreground/60"
                    fill="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path d="M12 12c2.21 0 4-1.79 4-4s-1.79-4-4-4-4 1.79-4 4 1.79 4 4 4zm0 2c-2.67 0-8 1.34-8 4v2h16v-2c0-2.66-5.33-4-8-4z" />
                  </svg>
                </div>
              </div>

              {/* Decorative ring */}
              <div className="absolute inset-0 w-64 h-64 md:w-80 md:h-80 mx-auto lg:mx-0 rounded-full border-4 border-accent/20 -translate-x-4 -translate-y-4" />

              {/* Experience badge */}
              <motion.div
                initial={{ opacity: 0, scale: 0.8 }}
                animate={isInView ? { opacity: 1, scale: 1 } : {}}
                transition={{ delay: 0.4, duration: 0.5 }}
                className="absolute -bottom-4 right-1/4 lg:right-auto lg:-right-4 bg-accent text-accent-foreground px-6 py-3 rounded-lg shadow-lg"
              >
                <p className="text-2xl font-bold">10+</p>
                <p className="text-sm">Anos de Mercado</p>
              </motion.div>
            </div>
          </motion.div>

          {/* Content */}
          <motion.div
            initial={{ opacity: 0, x: 30 }}
            animate={isInView ? { opacity: 1, x: 0 } : {}}
            transition={{ duration: 0.6, delay: 0.2 }}
          >
            <span className="inline-block px-4 py-2 bg-accent/10 text-accent rounded-full text-sm font-medium mb-4">
              Sobre Herbert Lemos
            </span>
            <h2 className="heading-section text-primary mb-6">
              Contabilidade com Tecnologia e Eficiência
            </h2>
            <p className="text-body mb-6">
              Com mais de uma década de experiência no mercado contábil, Herbert Lemos 
              se especializou em unir conhecimento técnico com as mais modernas ferramentas 
              tecnológicas para oferecer um serviço ágil, preciso e personalizado.
            </p>
            <p className="text-body mb-8">
              Nossa missão é simplificar a contabilidade para que você possa focar 
              no que realmente importa: fazer seu negócio crescer. Trabalhamos com 
              processos 100% digitais, garantindo praticidade e segurança em cada etapa.
            </p>

            <ul className="space-y-4">
              {highlights.map((item, index) => (
                <motion.li
                  key={item}
                  initial={{ opacity: 0, x: 20 }}
                  animate={isInView ? { opacity: 1, x: 0 } : {}}
                  transition={{ delay: 0.4 + index * 0.1 }}
                  className="flex items-center gap-3"
                >
                  <CheckCircle2 className="w-5 h-5 text-accent flex-shrink-0" />
                  <span className="text-foreground">{item}</span>
                </motion.li>
              ))}
            </ul>
          </motion.div>
        </div>
      </div>
    </section>
  );
};

export default AboutSection;
